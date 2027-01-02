"""Private 48 kHz mono trials for the aligned carrier, pulse shape and valve."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import secrets
import sys
import subprocess

import numpy as np
from scipy.signal import lfilter, resample_poly
import soundfile as sf

import vocal_probe as vp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import voice_lab as lab
from voice_trials import matched, residual_db
from voice_sweep import screen

RATE = 24000
FLAGS = "wide model pulses"


def low(x, hz):
    a = np.exp(-2 * np.pi * hz / RATE)
    return lfilter([1 - a], [1, -a], x)


def pulses(t):
    """Split halfway between estimated closures. No phase or pitch edits."""
    e = t["source"].astype(float)
    marks = np.flatnonzero(np.diff((t["cycle"] + 0.5) % 1) < -0.5) + 1
    k = np.arange(len(e))
    bounds = np.r_[0, marks, len(e)]
    length = np.diff(bounds)
    idx = np.repeat(np.arange(len(length)), length)
    phase = (k - bounds[idx]) / length[idx]
    reliable = abs(length * t["pitch"][bounds[:-1]] / RATE - 1) < 0.18
    reliable[[0, -1]] = False
    # Hold a single gain for each cycle. The random variable is a control
    # sequence, never injected into the waveform.
    draw = np.random.default_rng(42).uniform(-1, 1, len(length))
    seq = np.clip(draw - 0.24 * np.r_[0, draw[:-1]], -1, 1)
    amount = seq * reliable * np.bincount(idx, t["gate"] ** 2) / length
    depth = e * amount[idx]
    # Emphasize the closing flank. Remove the complex first harmonic of
    # the change per cycle. The tapered correction vanishes at the edges.
    window = np.sin(np.pi * phase) ** 2
    flank = window * (1 + 0.6 * np.sin(2 * np.pi * phase))
    span = length[idx] * 0.08
    slope = e - 0.5 * (np.interp(k - span, k, e) + np.interp(k + span, k, e))
    shape = flank * slope * amount[idx]
    for basis in [np.sin(2 * np.pi * phase), np.cos(2 * np.pi * phase)]:
        projection = np.bincount(idx, shape * basis)
        norm = np.bincount(idx, window * basis * basis)
        shape -= window * basis * (projection / np.maximum(norm, 1e-12))[idx]
    return depth, shape, bounds, amount


def valve(t, gap, moving):
    e = t["source"].astype(float)
    flow = lfilter([1], [1, -np.exp(-2 * np.pi * 65 / RATE)], e)
    speed = abs(flow) / (abs(flow) + np.sqrt(low(flow**2, 25) + 1e-12))
    gate = t["gate"].astype(float) ** 2
    effort = np.clip(t["strain"], 0, 1)
    area = speed * (0.6 + 0.4 * effort)
    # Dimensionless series constriction. The displacement is the causal
    # response of a damped mass to fluctuating pressure and flow.
    jet = area**2
    force = gate * (0.55 * area - 1.6 * jet)
    w = 2 * np.pi * 113 / RATE
    r = np.exp(-0.22 * w)
    a = [1, -2 * r * np.cos(w), r * r]
    motion = lfilter([sum(a)], a, force - low(force, 29))
    opening = np.clip(gap + moving * motion, 0.035, 1.0)
    transmission = opening / np.hypot(opening, area)
    block = (1 - transmission) * gate
    # Compensate only sustained attenuation, leave individual closures.
    delta = (low(block, 3) - block) * e - 0.68 * flow * np.diff(block, prepend=0.0)
    return delta, opening, transmission


def recovery(t, bounds, amount):
    """Keep groups of closures coherent without repeating a fixed pattern."""
    e = t["source"].astype(float)
    span = np.diff(bounds)
    k = np.arange(len(e))
    phase = (k - bounds[:-1].repeat(span)) / span.repeat(span)
    # Sustained engagement, shorter memory on lower fundamentals. Suppress
    # rapid alternating groups on sparse high vowels.
    pitch = t["pitch"][bounds[:-1]]
    blend = np.clip((pitch - 160) / 160, 0, 1)
    if len(amount) < 5:
        return np.zeros_like(e)
    s = np.convolve(amount, [0.16, 0.24, 0.28, 0.20, 0.12], mode="same")
    strength = ((0.74 - 0.55 * blend) * amount + (0.62 + 0.83 * blend) * s).repeat(span)
    opening = np.sin(np.pi * phase) ** 2
    # Change the body of the pulse more than its narrow leading edge.
    tilt = low(e, 1450)
    return strength * opening * (0.72 * e + 0.53 * tilt) * t["gate"]


def compare(probe, x, depth, neutral_only=False, fixed_gap=0.279):
    values = [depth, 0, 0, 0, 0, 0]
    candidate, t = vp.run(probe, x, values, FLAGS)
    e = t["source"]

    def replay(delta):
        y, u = vp.run(probe, x, values, FLAGS, replay=delta)
        for key in ["source", "cycle", "pitch", "gate", "speech"]:
            if not np.array_equal(t[key], u[key]):
                raise ValueError(f"Analysis changed: {key}")
        return y, u

    neutral, u = replay(np.zeros_like(e))
    if not np.array_equal(u["error"], t["error"]):
        raise ValueError("Neutral lattice mismatch")
    frames = lambda a: np.lib.stride_tricks.sliding_window_view(a, 480)[::120]
    power = lambda a: np.mean(frames(a.astype(float)) ** 2, axis=1)
    level = power(t["speech"])
    errors = 10 * np.log10(1e-20 + power(t["error"]) / np.maximum(level, 1e-20))
    active = level > level.max() * 1e-4
    meta = dict(
        carrier_db=vp.db(t["error"], t["speech"]),
        full_db=vp.db(neutral - x, x),
        worst_20ms_db=float(np.max(errors[active], initial=-200)),
        peak_error=float(abs(neutral - x).max()),
    )
    outputs = dict(dry=x, neutral=neutral)
    if neutral_only:
        return outputs, meta, t
    target = residual_db(x, candidate)
    outputs["candidate"] = candidate
    outputs["quiet"] = vp.run(probe, x, values, "wide model quiet")[0]
    depth_delta, shape, bounds, amount = pulses(t)
    static, _, tr = valve(t, fixed_gap, 0)
    moving, gap, mtr = valve(t, 0.28, 1.15)
    w = t["gate"].astype(float) ** 2
    if not w.any():
        w.fill(1)
    meta.update(
        target_db=target,
        static_gap=fixed_gap,
        mean_static=float(np.average(tr, weights=w)),
        mean_moving=float(np.average(mtr, weights=w)),
    )
    t.update(
        bounds=bounds,
        sequence=amount,
        gap=gap,
        static=tr,
        moving=mtr,
        depth_delta=depth_delta,
        shape_delta=shape,
        moving_delta=moving,
    )
    grouped = recovery(t, bounds, amount)
    for name, delta in [
        ("depth", depth_delta),
        ("shape", shape),
        ("static", static),
        ("moving", moving),
        ("grouped", grouped),
        ("return", 0.66 * grouped + 0.46 * moving),
    ]:
        # Keep the physical transformation bounded, log any unmatched arms.
        raw = replay(0.4 * delta)[0]
        limit = 1.0 if name == "depth" else 1.8
        gain = (
            min(limit, 0.4 * 10 ** ((target - residual_db(x, raw)) / 20))
            if depth
            else 0.0
        )
        y = replay(gain * delta)[0]
        outputs[name] = y
        meta[name] = dict(gain=gain, gap_db=residual_db(x, y) - target)
    return outputs, meta, t


def render(probe, path, out, args):
    x, rate = sf.read(path, always_2d=True)
    x = x.mean(axis=1)
    if rate != 48000:
        x = resample_poly(x, 48000, rate)
    if len(x) < 24000 or not np.isfinite(x).all():
        raise ValueError(path)
    out.mkdir(parents=True)
    outputs, meta, trace = compare(probe, x, args.depth, args.neutral, args.gap)
    if args.trace:
        np.savez_compressed(out / "trace.npz", **trace)
    measurements = [lab.measure(y) for y in outputs.values()]
    stats = {}
    for (name, y), z, m in zip(outputs.items(), matched(measurements), measurements):
        wav = out / (name + ".wav")
        sf.write(wav, z, 48000, subtype="PCM_24")
        result = sf.read(wav)[0]
        stats[name] = dict(
            hash=lab.digest(wav),
            level=lab.METER.integrated_loudness(result),
            peak=float(20 * np.log10(abs(resample_poly(result, 4, 1)).max())),
            residual=residual_db(x, y),
            gain_db=vp.db(z, y),
            **screen(measurements[0], m),
        )
    if (
        np.ptp([r["level"] for r in stats.values()]) > 0.2
        or max(r["peak"] for r in stats.values()) > -1
    ):
        raise ValueError("Level or peak mismatch")
    meta.update(
        stats=stats,
        probe=lab.digest(probe),
        input=lab.digest(path),
        rasp=args.depth,
        revision=subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip(),
        script=lab.digest(Path(__file__)),
    )
    (out / "results.json").write_text(json.dumps(meta, indent=2, default=float))
    print(
        path.stem,
        round(meta["full_db"], 1),
        {k: round(float(v["residual"]), 1) for k, v in stats.items()},
        flush=True,
    )


def blind(folder, pairs, out):
    """Use exactly the same matched exports for every pairing."""
    rng = secrets.SystemRandom()
    order = [(f, a, b) for f in sorted(folder.glob("*/results.json")) for a, b in pairs]
    order += [order[0], (order[-1][0], pairs[-1][0], pairs[-1][0])]
    rng.shuffle(order)
    out.mkdir(parents=True)
    key = []
    for i, (f, a, b) in enumerate(order):
        if rng.randrange(2):
            a, b = b, a
        for side, arm in [("A", a), ("B", b)]:
            (out / f"{i + 1:02}-{side}.wav").write_bytes(
                (f.parent / (arm + ".wav")).read_bytes()
            )
        key.append([f.parent.name, a, b])
    (folder / (out.name + "-key.json")).write_text(json.dumps(key, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("probe", type=Path)
    p.add_argument("inputs", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--trace", action="store_true")
    p.add_argument("--neutral", action="store_true")
    p.add_argument("--depth", type=float, default=55.0)
    p.add_argument("--gap", type=float, default=0.279)
    args = p.parse_args()
    if not 0 <= args.depth <= 100 or not 0.035 <= args.gap <= 1:
        p.error("Choose Rasp in [0,100] and a gap in [.035,1].")
    if len(set(f.stem.casefold() for f in args.inputs)) != len(args.inputs):
        p.error("Use different input stems.")
    args.out.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [
            pool.submit(render, args.probe.resolve(), path, args.out / path.stem, args)
            for path in args.inputs
        ]
        for job in jobs:
            job.result()
    if args.neutral:
        blind(args.out, [("dry", "neutral")], args.out / "transparency")
    else:
        blind(args.out, [("depth", "shape")], args.out / "pulses")
        blind(
            args.out,
            [("grouped", "return"), ("candidate", "return")],
            args.out / "recovery",
        )
        blind(
            args.out,
            [("candidate", "static"), ("candidate", "moving"), ("static", "moving")],
            args.out / "valves",
        )
