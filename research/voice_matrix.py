"""Private mono 48 kHz ablation runs. Write measurements without exporting audio."""
import argparse
import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

import vocal_probe as vp


def folding(x, rate):
    """Isolate two frozen nonlinearities on the same bandlimited input at 1x, 4x and 8x."""
    z = resample_poly(x.astype(float), rate, vp.RATE, window=("kaiser", 12))
    z /= np.sqrt(np.mean(z*z)+1.e-16)
    trim = rate//16
    def shape(factor):
        u = resample_poly(z, factor, 1, window=("kaiser", 12))
        a = 3*u+.58
        wet = np.stack((np.tanh(1.7*u+.27)-.263625, a/np.sqrt(1+a*a)))
        return resample_poly(wet, 1, factor, axis=1, window=("kaiser", 12))[:, trim:-trim]
    ref = shape(8)
    # Compare only the common 100 Hz to 4.8 kHz passband.
    def band(y):
        f = np.fft.rfftfreq(y.shape[-1], 1/rate)
        return abs(np.fft.rfft(y*np.hanning(y.shape[-1])))[:, (f >= 100) & (f <= 4800)]
    return [vp.db(err, base) for factor in [1, 4]
            for err, base in zip(band(shape(factor)-ref), band(ref))]


def cases():
    for depth in [35, 55, 100]:
        for flag in ["baseline", "memory"]:
            yield "memory", 0, depth, 0, vp.VARIANTS[flag]
    for flag in ["original", "floor", "free hz=55", "free hz=70", "free hz=85",
                 "coupled", "coupled follow-roll"]:
        yield "clock", 1, 100, 0, "wide pulse-body "+flag
    for effect in [0, 1]:
        for direct in ["1", ".5", ".25", "0"]:
            yield "direct", effect, 75, 0, "direct="+direct
        for flag in ["", "tilt", "excite", "tilt excite"]:
            yield "tilt", effect, 75, 0, ("wide v2 direct=0 sharp=1.18 "+flag).strip()
        # Use the same non-resonant baseline for each shift. Otherwise
        # the moving Growl resonator owns the trace of the applied F1/F2.
        for option in ["", "shift=.03", "shift=.06"]:
            yield "tract", effect, 75, 0, ("wide v2 "+option).strip()
        for auto in [0, 100]:
            for amount in ["0", ".5", "1"]:
                yield "effort", effect, 75, auto, "wide model random="+amount
        for option in ["quiet", "stationary", "am-air", "air"]:
            yield "air", effect, 75, 0, "wide model "+option
        for option in ["model", "wide model"]:
            yield "rate", effect, 75, 0, option
        for option in ["wide align", "wide align obstruct", "wide articulation"]:
            yield "closure", effect, 75, 0, option


def run(args, path):
    x = vp.read(path)
    name = path.stem
    digest = hashlib.sha256(x.tobytes()).hexdigest()
    rows = []
    for group, effect, depth, auto, flags in cases():
        v = [0]*6
        v[effect], v[-1] = depth, auto
        y, t = vp.run(args.probe, x, v, flags)
        rate = 24000 if "wide" in flags else 12000
        row = dict(name=name, group=group, effect=effect, depth=depth, auto=auto, flags=flags)
        row.update(vp.describe(x, y, t, rate))
        for band in ["f1", "f2"]:
            for key in ["target", "applied"]:
                field = band+"_"+key
                z = t[field]
                row[field+"_p95"] = np.percentile(abs(z), 95)
        if group in {"clock", "closure"}:
            windows = [w for w in vp.phrase_windows(x, y, t, rate) if w["dry_hz"] is not None]
            row["window_count"] = len(windows)
            for key in ["offset_hz", "coherence", "harmonic_fraction", "periodicity_db", "third_grid_db"]:
                samples = [w[key] for w in windows if w[key] is not None]
                row[key] = np.median(samples) if samples else None
        row["digest"] = digest
        rows.append(row)
    for rate in [12000, 24000]:
        values = folding(x, rate)
        rows.append(dict(name=name, digest=digest, group="folding", rate=rate,
                         sat=values[0], pressed=values[1], sat4=values[2], pressed4=values[3]))
    print(name, len(rows), flush=True)
    return rows


def tracking(probe):
    for name, x in vp.controls():
        if name.startswith("am"):
            continue
        for flags in ["wide model", "wide model yin"]:
            _, d = vp.run(probe, x, [75, 0, 0, 0, 0, 0], flags)
            t = np.arange(len(d["pitch"]))/24000
            hz = (450+12.5*np.cos(10*np.pi*t) if name == "vibrato" else
                  156+38.5*t if name == "glide" else float(name))
            valid = t >= .1
            gated = (d["gate"] > .8) & valid
            octave = abs(np.log2(d["pitch"]/hz)) > .75
            yield dict(name=name, group="tracking", flags=flags,
                       coverage=gated.sum()/valid.sum(), wrong=(octave & gated).sum(),
                       counted=gated.sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("inputs", type=Path, nargs="+")
    args = parser.parse_args()
    with ThreadPoolExecutor(3) as pool:
        rows = [r for part in pool.map(lambda p: run(args, p), args.inputs) for r in part]
    rows.extend(tracking(args.probe))
    with args.output.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
