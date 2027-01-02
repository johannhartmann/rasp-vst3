"""Capture private, sample-aligned vocal pairs and automation stress runs for audio_quality.py."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import resample_poly

import check_vst as vst

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"research"))
import vocal_probe as vp  # noqa: E402

EFFECTS = {"rasp": 0, "growl": 1, "creaking": 2, "melodic": 3, "striking": 3}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def automate(bundle, x, rate):
    # Cut a real vocal into an exact pause. Exercise simultaneous changes,
    # block edges, both bypass transitions and a continuous parameter ramp.
    z = resample_poly(x.astype(float), rate, vp.RATE)
    centre = int(np.argmax(np.abs(z)))
    i = max(0, min(len(z)-rate, centre-rate//2))
    z = z[i:i+rate]
    z *= 10**(-3/20)/max(abs(z))
    z = np.concatenate((z, np.zeros(rate//5), z))
    t = len(z)-len(z[:rate])
    frames = [0, 31, 32, 127, 1023, 1024, len(z)//5, len(z)//3, t, t+17]
    events = [(frame, j, float((k+j)%2)) for k, frame in enumerate(frames) for j in range(1, 7)]
    events += [(t+128*k, 4, k/60) for k in range(1, 61)]
    events += [(t+401, 7, 1), (t+553, 7, 0)]
    events.sort()
    wet, state, meta = vst.native(bundle, z, rate, 32, events)
    errors = []
    for block, mixed in [(32, False), (127, False), (1024, False), (1024, True)]:
        other, saved, info = vst.native(bundle, z, rate, -block, events, mixed=mixed)
        if saved != state or info["latency"] != meta["latency"] or not np.isfinite(other).all():
            raise ValueError(f"Invalid queued render at {rate} Hz, block {block}")
        errors.append(float(np.max(abs(wet-other))))
    return dict(dry=z.astype("f"), wet=wet, rate=rate, block_errors=errors,
                event_frames=sorted(set(e[0] for e in events)), latency=meta["latency"])


def capture(args, entry):
    index, path = entry
    x = vp.read(path)
    if not np.any(abs(x) > .001) or len(x) < vp.RATE:
        raise ValueError("Provide at least one second of non-silent singing")
    off = [(0, i, 0) for i in range(1, 7)]
    dry, _, meta = vst.native(args.bundle, x, vp.RATE, 128, off)
    if not np.array_equal(dry, x) or meta["latency"] != 96:
        raise ValueError("Dry identity or latency failed")
    modules = {"current": digest(Path(meta["path"]))}
    for effect in args.effect:
        v = [0]*6
        v[EFFECTS[effect]] = args.depth
        v[4] = 100*int(effect == "striking")
        events = [(0, j+1, val/100) for j, val in enumerate(v)]
        wet, _, info = vst.native(args.bundle, x, vp.RATE, 128, events)
        baseline, _, old = vst.native(args.baseline, x, vp.RATE, 128, events, version=args.previous_version)
        modules["baseline"] = digest(Path(old["path"]))
        flags = vp.VARIANTS[args.variant]
        pre, _ = vp.run(args.probe, x, v, flags+" before-knee")
        check, _ = vp.run(args.probe, x, v, flags)
        if (info["latency"] != meta["latency"] or not np.isfinite(wet).all()
                or not np.isfinite(baseline).all() or np.max(abs(check-wet)) > 1e-6):
            raise ValueError(f"Check probe selection and host output for {path.name} {effect}")
        np.savez(args.out/f"{index}-{effect}.npz", dry=dry, wet=wet, previous=baseline,
                 before=pre, rate=vp.RATE, latency=meta["latency"])
    for rate in args.automation:
        np.savez(args.out/f"{index}-auto{rate}.npz", **automate(args.bundle, x, rate))
    print(path.stem, flush=True)
    return dict(name=path.stem, sha256=digest(path), modules=modules)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("probe", "bundle", "baseline", "host", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--arch", required=True)
    parser.add_argument("--previous-version", default=vst.VERSION)
    parser.add_argument("--variant", choices=["rebound", "articulation", "pulse-body", "physics", "candidate"],
                        default="rebound")
    parser.add_argument("--depth", type=int, default=100, choices=range(1, 101), metavar="1..100")
    parser.add_argument("--effect", action="append", choices=EFFECTS)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("input", nargs="+", type=Path)
    args = parser.parse_args()
    args.automation = [44100, 48000, 96000]
    args.effect = list(dict.fromkeys(args.effect or EFFECTS))
    args.bundle = args.bundle.resolve()
    args.baseline = args.baseline.resolve()
    args.probe = args.probe.resolve()
    vst.HOST = args.host.resolve()
    vst.ARCH = args.arch
    args.out.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(args.jobs) as pool:
        sources = list(pool.map(lambda item: capture(args, item), enumerate(args.input)))
    manifest = dict(sources=sources, variant=args.variant, depth=args.depth, arch=args.arch,
                    effects=args.effect, rates=args.automation, version=vst.VERSION,
                    previous_version=args.previous_version, probe=digest(args.probe), host=digest(vst.HOST))
    (args.out/"manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
