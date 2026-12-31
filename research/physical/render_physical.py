"""Reproduce the offline physical A/B lab from a local checkout and dry takes."""

import argparse
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from prepare_inputs import default_takes
import subprocess
import numpy as np
import soundfile as sf
import parselmouth
from physical_motion import render, Parameters
from contact_motion import render_contacts, ContactSettings
from physical_baselines import baselines
from physical_player import build, LABELS

RATE = 48000
TARGET = -28.0
ROOT = Path(__file__).resolve().parent


def read(path):
    if path.suffix.lower() == ".wav":
        x, s = sf.read(path)
        if x.ndim == 1 and s == RATE:
            return x
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(path),
        "-ar",
        str(RATE),
        "-ac",
        "1",
        "-f",
        "f32le",
        "pipe:1",
    ]
    return np.frombuffer(subprocess.check_output(cmd), "<f4").astype(float)


def measure(x):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-f",
        "f32le",
        "-ar",
        str(RATE),
        "-ac",
        "1",
        "-i",
        "pipe:0",
        "-af",
        "loudnorm=I=-23:TP=-2:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ]
    log = subprocess.run(
        cmd, input=x.astype("<f4").tobytes(), capture_output=True, check=True
    ).stderr.decode()
    stats = json.loads(log[log.rfind("{") : log.rfind("}") + 1])
    return float(stats["input_i"]), float(stats["input_tp"])


def align(x, target):
    # FFmpeg is a meter here. Its processed signal is discarded.
    level, tp = measure(x)
    if not np.isfinite(level):
        raise ValueError("No measurable integrated loudness")
    gain = target - level
    if tp + gain > -1.02:
        raise ValueError(
            f"Insufficient true-peak room. Choose an overall target below {level-tp-1.1:.1f} LUFS"
        )
    return x * 10 ** (gain / 20), gain


def pitch(x):
    return (
        parselmouth.Sound(x, RATE)
        .to_pitch_ac(0.005, 68, pitch_ceiling=820)
        .selected_array
    )


def export(key, y, x, ref, dest, target):
    if y.shape != x.shape or not np.isfinite(y).all():
        raise ValueError(key)
    matched, gain = align(y, target)
    path = dest / (key + ".flac")
    sf.write(path, matched, RATE, subtype="PCM_24")
    z, s = sf.read(path)
    assert z.shape == x.shape and s == RATE and np.max(np.abs(matched - z)) < 2**-22
    measured, peak = measure(z)
    assert abs(measured - target) < 0.11 and peak < -1.0
    reliable = (ref["frequency"] > 0) & (ref["strength"] > 0.7)
    freq = pitch(z)["frequency"]
    cents = 1200 * np.log2(np.maximum(10, freq[reliable]) / ref["frequency"][reliable])
    return dict(
        lufs=measured,
        dbtp=peak,
        gain_db=round(gain, 3),
        samples=len(x),
        pitch_within_50_cents_pct=(
            round(float(100 * np.mean(np.abs(cents) < 50)), 2)
            if reliable.any()
            else None
        ),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def process(job):
    item, repo, out, target, p = job
    path = Path(item["path"])
    dest = out / item["id"]
    dest.mkdir(exist_ok=True, parents=True)
    x = read(path)
    if len(x) < RATE // 2 or not np.isfinite(x).all():
        raise ValueError(str(path))
    ref = pitch(x)
    y, tr, diag = render(x, p)
    # Replace just the two exploratory contact modes in the full offline lab.
    # Preserve the old implementations as the A renders in render_contacts.py.
    auto = tuple((s, expr, expr) for s, expr, _, _ in p.automation)
    contact_settings = ContactSettings(
        rattle=p.intensity, creak=p.intensity, automation=auto
    )
    contact, ct, _ = render_contacts(x, contact_settings)
    diag["contact_parameters"] = asdict(contact_settings)
    # Keep only meaningful trace fields for the new rattle and creaking paths.
    for name in ("contact", "rattle_rate", "rattle_ratio", "rattle_phase"):
        tr.pop(name, None)
    tr.update({"v2_" + key: val for key, val in ct.items() if key != "time"})
    y["new_rattle"] = contact["rattle"]
    y["new_creak"] = contact["creak"]
    variants = {"dry": x, **baselines(x, repo), **y}
    assert set(variants) == set(LABELS)
    step = 10  # 2 kHz internal controls, report every 5 ms
    np.savetxt(
        dest / "controls.csv",
        np.column_stack(list(tr.values()))[::step],
        delimiter=",",
        fmt="%.6f",
        header=",".join(tr.keys()),
        comments="",
    )
    mask = tr["gate"] > 0.7
    if mask.any():
        diag["secondary_rate_5_50_95_hz"] = (
            np.percentile(tr["rate"][mask], [5, 50, 95]).round(3).tolist()
        )
        diag["ratio_candidates"] = np.unique(tr["ratio"][mask]).astype(int).tolist()
        diag["rms_pull_hz"] = float(
            np.sqrt(np.mean((tr["rate"][mask] - tr["free"][mask]) ** 2))
        )
    diag["dry_samples"] = len(x)
    diag["input_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    outputs = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = {
            key: pool.submit(export, key, variants[key], x, ref, dest, target)
            for key in LABELS
        }
        for key, job in jobs.items():
            outputs[key] = job.result()
    result = dict(
        source=item["id"], diagnostics=diag, parameters=asdict(p), files=outputs
    )
    (dest / "measurements.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        item["id"],
        len(outputs),
        "variants, maximum true peak",
        max(m["dbtp"] for m in outputs.values()),
        flush=True,
    )
    return result


def player(out, items, target):
    tracks = [
        dict(
            title=s["title"],
            note=s["note"],
            credit=s["credit"],
            files={key: out / s["id"] / (key + ".flac") for key in LABELS},
        )
        for s in items
    ]
    build(out / "throat-riot-Listening-Lab.html", tracks, bits=16, lufs=target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT.parent.parent)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--target", type=float, default=TARGET)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--intensity", type=float, default=1.0)
    parser.add_argument("--lock-hz", type=float, default=5.2)
    parser.add_argument("--free-hz", type=float, default=69.0)
    parser.add_argument("--tract", type=float, default=1.0)
    parser.add_argument("--rasp", type=float, default=1.0, help="Fine depth, 0 to 1")
    parser.add_argument("--growl", type=float, default=1.0, help="Roll depth, 0 to 1")
    parser.add_argument(
        "--automation", type=Path, help="CSV with time,expression,rasp,growl columns"
    )
    parser.add_argument("--no-player", action="store_true")
    parser.add_argument(
        "paths", nargs="*", type=Path, help="Optional custom dry vocals"
    )
    args = parser.parse_args()
    if args.paths:
        items = [
            dict(
                id=f"take{i:02d}",
                title=path.stem,
                note="Custom vocal",
                credit="Local input",
                path=str(path.resolve()),
            )
            for i, path in enumerate(args.paths, 1)
        ]
    else:
        items = default_takes()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    automation = ()
    if args.automation:
        points = np.loadtxt(args.automation, delimiter=",", skiprows=1, ndmin=2)
        if not len(points):
            raise ValueError("Empty automation file")
        automation = tuple(map(tuple, points.tolist()))
    parameters = Parameters(
        intensity=args.intensity,
        lock_hz=args.lock_hz,
        free_hz=args.free_hz,
        tract=args.tract,
        rasp=args.rasp,
        growl=args.growl,
        automation=automation,
    )
    jobs = [(item, args.repo.resolve(), out, args.target, parameters) for item in items]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(process, jobs))
    (out / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")
    if not args.no_player:
        player(out, items, args.target)


if __name__ == "__main__":
    main()
