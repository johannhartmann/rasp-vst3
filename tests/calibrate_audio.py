"""Known-fault controls on private singing. No changed audio leaves memory."""
import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

from audio_faults import defects, peak_correction


def trials(path, seed):
    with np.load(path) as take:
        x, y = take["dry"].astype(float), take["wet"].astype(float)
        rate = int(take["rate"])
        correction = peak_correction(x, take["before"].astype(float))
    if rate != 48000:
        raise ValueError("Calibration uses the 48 kHz steady-control renders")
    clean = defects(x, y, rate, correction)
    rng = np.random.default_rng(seed)
    grid = np.arange(1000+rng.integers(0, 360), len(x)-1000, 720)
    active = grid[uniform_filter1d(x*x, size=480)[grid] > .01**2]
    targets = np.sort(rng.choice(active, min(60, len(active)), replace=False))
    if len(targets) < 10:
        raise ValueError(f"Too little active singing in {path}")
    signs = rng.choice([-1, 1], len(targets))
    for fault in ("impulse", "step", "rounded", "dropout"):
        for level in ([None] if fault == "dropout" else [-30, -45, -60]):
            z = y.copy()
            for i, sign in zip(targets, signs):
                amplitude = sign * 10**((level or 0)/20)
                if fault == "impulse":
                    z[i] += amplitude
                elif fault == "step":
                    z[i:i+120] += amplitude*(.5+.5*np.cos(np.arange(120)*np.pi/120))
                elif fault == "rounded":
                    z[i:i+12] += amplitude*np.hanning(12)
                else:
                    z[i:i+48] = 0
            key = "dropout" if fault == "dropout" else "click"
            hits = defects(x, z, rate, correction)[key]
            # Do not credit predictions already present on the untouched pair.
            locations = [j for j in hits if not any(abs(j-k) <= 48 for k in clean[key])]
            detected = sum(any(i-12 <= j <= i+48 for j in locations) for i in targets)
            yield dict(take=path.parent.name+"/"+path.stem, seed=seed, fault=fault, level=level, injected=len(targets),
                       hits=detected, percent=round(100*detected/len(targets), 2),
                       control_flags=len(clean[key]), seconds=len(x)/rate)


def calibrate(paths, output, seed=421):
    rows = [r for i, path in enumerate(paths) for r in trials(path, seed+i)]
    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    summary = []
    for fault, level in dict.fromkeys((r["fault"], r["level"]) for r in rows):
        part = [r for r in rows if (r["fault"], r["level"]) == (fault, level)]
        hits = sum(r["hits"] for r in part)
        total = sum(r["injected"] for r in part)
        summary.append(dict(fault=fault, level=level, hits=hits, total=total,
                            required=level != -60))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=421)
    args = parser.parse_args()
    for row in calibrate(sorted(args.folder.glob("*-striking.npz")), args.out, args.seed):
        print(row)
