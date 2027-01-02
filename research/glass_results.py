"""Measure the forward model by actual closure landmarks, not command F0."""

from pathlib import Path
import csv
import json
import sys
import hashlib

import numpy as np
from scipy.signal import find_peaks
from matplotlib import pyplot as plt
from glass_measure import REV

FS = 48000


def measure(data, start, stop):
    raw, area, flow, gap, sound = data[int(start * FS) : int(stop * FS)].T
    # True-fold maximum closing velocity. Select one per cycle using an
    # area-derived rate, then verify the spread of cycle durations.
    freq = np.fft.rfftfreq(len(raw), 1 / FS)
    spec = abs(np.fft.rfft((raw - raw.mean()) * np.hanning(len(raw))))
    hz = freq[np.argmax(spec * ((freq > 80) & (freq < 550)))]
    marks, _ = find_peaks(
        -np.diff(raw), distance=0.68 * FS / hz, prominence=0.12 * np.max(-np.diff(raw))
    )
    if len(marks) < 3:
        raise ValueError("Too few fold closures")
    periods = np.diff(marks)
    f0 = FS / np.median(periods)
    pos = marks[:-1, None] + np.arange(128)[None, :] * periods[:, None] / 128

    def cycles(x):
        return np.interp(pos, np.arange(len(raw)), x)

    aligned = cycles(flow)
    contour = np.mean(aligned, axis=0)
    h = np.fft.rfft(cycles(sound), axis=1)[:, 1:6] / 64
    power = np.mean(abs(h) ** 2, axis=0)
    # Phase relative to H1, referenced to closure.
    phase = np.angle(np.mean(h[:, 1] * np.exp(-2j * np.angle(h[:, 0]))))
    peak = raw > 0.8 * raw.max()
    shoulder = (raw > 0.2 * raw.max()) & (raw < 0.4 * raw.max())
    ratio = area / np.maximum(raw, 1e-10)
    spec = abs(np.fft.rfft((sound - sound.mean()) * np.hanning(len(raw)))) ** 2
    mask = (freq > 70) & (freq < 4500)
    off = abs(freq / f0 - np.round(freq / f0)) > 0.12
    pitch = np.sum(spec[abs(freq - f0) < 0.09 * f0])
    half = np.sum(spec[abs(freq - f0 / 2) < 0.09 * f0])
    return dict(
        hz=f0,
        cycles=len(periods),
        period_cv=periods.std() / periods.mean(),
        flow_rms=np.std(flow),
        gap_mm=1000 * gap.min(),
        peak=ratio[peak].mean(),
        shoulder=ratio[shoulder].mean(),
        h2_phase=phase,
        off_grid=spec[mask & off].sum() / max(spec[mask].sum(), 1e-20),
        half_db=10 * np.log10((half + 1e-20) / (pitch + 1e-20)),
        **{f"h{i + 1}": 10 * np.log10(p + 1e-20) for i, p in enumerate(power)},
    ), contour


def report(root):
    fig, axes = plt.subplots(3, 4, figsize=(14, 9), layout="constrained")
    results = []
    hashes = {}
    for i, reg in enumerate(["low", "mid", "high"]):
        for j, vowel in enumerate(["a", "u"]):
            tag = f"{reg}-{vowel}"
            for k, arm in enumerate(["open", "repeat", "medium", "strong"]):
                path = root / f"{tag}-{arm}.bin"
                hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
                data = np.fromfile(path, "<f8").reshape(-1, 5)
                assert data.shape == (38400, 5) and np.isfinite(data).all()
                if k == 1:
                    assert hashes[path.name] == hashes[f"{tag}-open.bin"]
                for section, lo, hi in [
                    ("attack", 0.04, 0.18),
                    ("hold", 0.2, 0.5),
                    ("glide", 0.5, 0.75),
                ]:
                    row, pulse = measure(data, lo, hi)
                    results.append(dict(case=tag, arm=arm, section=section, **row))
                    if section != "hold" or k == 1:
                        continue
                    a, b = axes[i, 2 * j : 2 * j + 2]
                    a.plot(np.arange(128) / 128, pulse, label=arm)
                    a.set(title=tag, xlabel="Cycle after closure", ylabel="Flow (ml/s)")
                    b.plot(range(1, 6), [row[f"h{p}"] for p in range(1, 6)], "o-")
                    b.set(xlabel="Harmonic", ylabel="Output (dB)")
                    if arm == "strong":
                        print(
                            tag,
                            round(row["hz"]),
                            round(row["peak"], 2),
                            round(row["shoulder"], 2),
                            round(row["half_db"], 1),
                        )
    axes[0, 0].legend()
    fig.savefig(root / "cycles.png")
    with (root / "metrics.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0])
        writer.writeheader()
        writer.writerows(results)
    (root / "manifest.json").write_text(
        json.dumps(
            dict(
                revision=REV,
                rate=FS,
                seed=7,
                settings=Path(__file__).with_name("glass_measure.rs").read_text(),
                hashes=hashes,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
