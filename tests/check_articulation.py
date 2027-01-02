"""Screen private human phrases through the native articulation VST3 and probe."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
import soundfile as sf

import voice_lab as lab
from voice_sweep import EFFECTS, screen

sys.path.insert(0, str(lab.ROOT / "research"))
import vocal_probe as vp  # noqa: E402


def cases():
    yield "dry", 0, [0]*6
    for depth in (35, 55, 100):
        for effect, knob in EFFECTS.items():
            settings = [0]*6
            settings[knob] = depth
            settings[4] = 100 if effect == "striking" else 0
            yield effect, depth, settings
        yield "blend", depth, [depth]*4+[100, depth]


def measure(args, path):
    x = vp.read(path)
    dry = lab.measure(x)
    digest = lab.digest(path)
    for effect, depth, values in cases():
        y, meta = lab.render_samples(args.bundle, x, values, lab.vst.VERSION)
        if meta["latency"] != 96 or (effect == "dry" and not np.array_equal(x, y)):
            raise ValueError(f"{path.name} failed latency or dry identity")
        difference = None
        if depth in (0, 100):
            reference, _ = vp.run(args.probe, x, values, vp.VARIANTS[args.variant])
            difference = float(np.max(abs(reference-y)))
            if difference > 1.e-6:
                raise ValueError(f"{path.name} {effect} differs from probe by {difference}")
        stats = screen(dry, lab.measure(y))
        if args.audio:
            sf.write(args.out/f"{path.stem}-{effect}-{depth}.wav", y, lab.RATE, subtype="FLOAT")
        yield dict(voice=path.stem, source=digest, effect=effect, depth=depth,
                   probe_difference=difference, **stats)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--variant", choices=("articulation", "rebound"), default="articulation")
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--host", required=True, type=Path)
    parser.add_argument("--arch", required=True, help="Native host architecture such as x86_64-win")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--audio", action="store_true", help="Also write private raw host renders")
    parser.add_argument("input", nargs="+", type=Path)
    args = parser.parse_args()
    if len({p.stem.casefold() for p in args.input}) != len(args.input):
        parser.error("Use distinct file stems")
    lab.vst.HOST = args.host.resolve()
    lab.vst.ARCH = args.arch
    args.bundle = args.bundle.resolve()
    args.probe = args.probe.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    problems = []
    with (args.out/"screen.csv").open("w", newline="", encoding="utf-8") as file:
        writer = None
        for path in args.input:
            for row in measure(args, path):
                if writer is None:
                    writer = csv.DictWriter(file, fieldnames=row.keys())
                    writer.writeheader()
                writer.writerow(row)
                if row["clipped"] or row["peak_dbtp"] >= 0 or row["spikes"] or row["longest_changed_ms"] > 350:
                    problems.append((row["voice"], row["effect"], row["depth"], row["start_s"]))
            print(path.stem, flush=True)
    if problems:
        raise SystemExit(f"Inspect overload, impulse or pitch flags in screen.csv at {problems}")


if __name__ == "__main__":
    main()
