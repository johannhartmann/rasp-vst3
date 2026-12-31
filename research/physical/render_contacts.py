"""Render rattle and pitched creaking from a new vocal or the six reference takes.

In a trusted throat-riot checkout, also render the previous and repository
comparisons. For just the new effects and dry vocal, use --new-only.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from prepare_inputs import default_takes
import numpy as np
from scipy import signal, ndimage as ndi
import soundfile as sf

from contact_motion import render_contacts, ContactSettings
from physical_motion import render as previous
from physical_baselines import _offline
from contact_player import build, LABELS
from render_physical import read, pitch, export, measure, align, RATE, TARGET

ROOT = Path(__file__).resolve().parent


def originals(x, repo):
    """Match the two earlier upstream Python research renders exactly."""
    Phrase, rattle = _offline(repo.resolve() / "research")
    source = Phrase(x)
    layers = source.layers()
    w = source.weights["rattle"][::48]
    weights = np.fromiter((float("%.5f" % z) for z in w), float, count=len(w))
    return dict(
        phrase_creak=x + 0.73 * layers["creak"],
        rattle_melodic=rattle(x, weights, source.conf)["melodisch"],
    )


def diagnostics(path, ref, focus):
    """Second measurement of octave errors and modulation on the decoded file."""
    x, s = sf.read(path)
    assert s == RATE
    freq = pitch(x)["frequency"]
    voiced = (ref["frequency"] > 0) & (ref["strength"] > 0.7)
    octave = np.zeros(len(freq), dtype=bool)
    octave[voiced] = (
        np.abs(
            1200 * np.log2(np.maximum(10, freq[voiced]) / ref["frequency"][voiced])
            + 1200
        )
        < 50
    )
    blocks, _ = ndi.label(octave)
    run = max(np.bincount(blocks)[1:], default=0)
    # Downsample the Hilbert envelope before isolating modulation bands.
    # No pitch-synchronous resynthesis is used in this measurement.
    filt = signal.butter(4, [1200, 4000], fs=s, btype="bandpass", output="sos")
    env = abs(signal.hilbert(signal.sosfiltfilt(filt, x)))
    env = signal.resample_poly(env, 1, 24)
    active = focus > 0.7

    def modulation(a, b):
        filt = signal.butter(3, [a, b], fs=2000, btype="bandpass", output="sos")
        z = signal.sosfiltfilt(filt, env)
        if not active.any() or np.linalg.norm(env[active]) < 1e-8:
            return None
        return round(
            float(100 * np.linalg.norm(z[active]) / np.linalg.norm(env[active])), 2
        )

    return dict(
        octave_down_pct=(
            round(float(100 * octave[voiced].mean()), 2) if voiced.any() else None
        ),
        longest_octave_down_ms=5 * int(run),
        upper_mod_4_13_pct=modulation(4, 13),
        upper_mod_40_110_pct=modulation(40, 110),
    )


def csv(file, tr):
    np.savetxt(
        file,
        np.column_stack(list(tr.values())),
        fmt="%.6f",
        delimiter=",",
        header=",".join(tr.keys()),
        comments="",
    )


def render_take(job):
    item, args, settings = job
    path = Path(item["path"])
    dest = args.output / item["id"]
    dest.mkdir()
    x = read(path)
    current, tr, pulses = render_contacts(x, settings)
    ref = pitch(x)
    variants = dict(dry=x, **current)
    if not args.new_only:
        old, _, _ = previous(x)
        variants.update(old_rattle=old["new_rattle"], old_creak=old["new_creak"])
        variants.update(originals(x, args.repo))
        assert set(variants) == set(LABELS)
    csv(dest / "controls.csv", tr)
    csv(dest / "closures.csv", pulses)

    def write(k):
        y = variants[k]
        stats = export(k, y, x, ref, dest, args.target)
        stats.update(diagnostics(dest / (k + ".flac"), ref, tr["focus"]))
        err = np.linalg.norm(y - x) / np.linalg.norm(x)
        if err > 0:
            stats["raw_difference_db"] = round(float(20 * np.log10(err)), 2)
        return stats

    with ThreadPoolExecutor(max_workers=2) as pool:
        files = dict(zip(variants, pool.map(write, variants)))
    info = dict(
        source=item["id"],
        input_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        seconds=len(x) / RATE,
        settings=asdict(settings),
        files=files,
    )
    (dest / "measurements.json").write_text(json.dumps(info, indent=2) + "\n")
    print(
        item["id"],
        {k: s["pitch_within_50_cents_pct"] for k, s in files.items()},
        flush=True,
    )
    return info


def player(root, items, target):
    tracks = [
        dict(
            title=i["title"],
            note=i["note"],
            credit=i["credit"],
            files={k: root / i["id"] / (k + ".flac") for k in LABELS},
        )
        for i in items
    ]
    build(root / "throat-riot-Rattle-Creaking.html", tracks, bits=16, lufs=target)


def reel(root, target):
    # Re-match each extracted listening segment separately. Include long lines
    # and a complete hummed register change in addition to the held-vowel test.
    sections = [
        ("rise", 19.94, None, [(0, "old_rattle"), (8, "rattle")]),
        ("freestyle", 0.44, 8.15, [(16, "old_creak"), (25, "creak")]),
        (
            "ah",
            0,
            None,
            [(34, "old_creak"), (37, "creak"), (40, "old_rattle"), (43, "rattle")],
        ),
        ("glide", 0, None, [(46, "dry"), (54, "rattle"), (62, "creak")]),
    ]
    reel = np.zeros(70 * RATE)
    ramp = np.sin(np.linspace(0, np.pi / 2, 384)) ** 2
    seg = []
    for src, start, end, parts in sections:
        for at, key in parts:
            x, s = sf.read(root / src / (key + ".flac"))
            assert s == RATE
            y = x[round(start * s) : None if end is None else round(end * s)].copy()
            y[:384] *= ramp
            y[-384:] *= ramp[::-1]
            y, _ = align(y, target)
            i = at * RATE
            assert not np.any(reel[i : i + len(y)])
            reel[i : i + len(y)] = y
            seg.append(
                dict(
                    at=at, source=src, version=key, start=start, end=end, samples=len(y)
                )
            )
    dest = root / "throat-riot-Rattle-Creaking-AB.wav"
    sf.write(dest, reel, RATE, subtype="PCM_24")
    z, s = sf.read(dest)
    assert s == RATE and np.max(abs(z - reel)) < 2**-22
    for part in seg:
        j = part["at"] * s
        level, pk = measure(z[j : j + part["samples"]])
        assert abs(level - target) < 0.11 and pk < -1
        part.update(lufs=level, dbtp=pk)
    (root / "reel.json").write_text(json.dumps(seg, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT.parent.parent)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--target", type=float, default=TARGET)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--rattle", type=float, default=1.0)
    parser.add_argument("--creak", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=55031)
    parser.add_argument(
        "--automation", type=Path, help="CSV with time,rattle,creak columns"
    )
    parser.add_argument(
        "--new-only",
        action="store_true",
        help="Dry and revised FLAC files without a checkout",
    )
    parser.add_argument("--no-player", action="store_true")
    parser.add_argument("paths", nargs="*", type=Path)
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
    auto = ()
    if args.automation:
        points = np.loadtxt(args.automation, skiprows=1, delimiter=",", ndmin=2)
        if not len(points):
            raise ValueError("Empty automation file")
        auto = tuple(map(tuple, points.tolist()))
    if (
        not args.new_only
        and not (args.repo / "research" / "rattle_motion.py").is_file()
    ):
        parser.error(
            "Supply a trusted repository via --repo or use --new-only to render without one"
        )
    settings = ContactSettings(
        rattle=args.rattle, creak=args.creak, seed=args.seed, automation=auto
    )
    args.output.mkdir(exist_ok=False, parents=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(render_take, [(i, args, settings) for i in items]))
    (args.output / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")
    if not args.new_only:
        if not args.no_player:
            player(args.output, items, args.target)
        if not args.paths:
            reel(args.output, args.target)


if __name__ == "__main__":
    main()
