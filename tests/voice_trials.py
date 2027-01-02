"""Private, level-matched blind trials using the same native host as voice_lab."""
import argparse
import csv
import json
from pathlib import Path
import random
import re
import subprocess
import sys
from statistics import median

import numpy as np
import soundfile as sf

import voice_lab as lab
from voice_sweep import EFFECTS, screen


def matched(measurements):
    target = min(-23., *(z[1]-z[2]-1.5 for z in measurements))
    return [z[0]*10**((target-z[1])/20) for z in measurements]


def residual_db(x, y):
    """Energy outside a scaled dry copy. This does not measure perceived roughness."""
    x = np.asarray(x, dtype=np.float64)
    energy = max(float(x @ x), 1e-20)
    delta = y - x * ((x @ y) / energy)
    return 10 * np.log10(max((delta @ delta) / energy, 1e-16))


def closest_depth(process, depth, target):
    best = None
    tried = set()
    for _ in range(5):
        if depth in tried:
            break
        tried.add(depth)
        samples, level, latency, module = process(depth)
        error = target - level
        if best is None or abs(error) < best[0]:
            best = (abs(error), depth, samples, level, latency, module)
        if abs(error) <= .3:
            break
        depth = max(1, min(100, round(depth * 10**(error/20))))
    return best[1:]


def generate(args):
    if args.probe:
        sys.path.insert(0, str(lab.ROOT/"research"))
        import vocal_probe as probe
        labels = [args.against, args.variant]
        if len(set(labels)) != 2 or any(label not in probe.VARIANTS for label in labels):
            raise ValueError(f"Choose two distinct variants from {list(probe.VARIANTS)}")
        probe_hash = lab.digest(args.probe)
    else:
        lab.prepare(args.bundle, args.host, args.version)
        reference = lab.LAB / lab.manifest.get("bundle", "throat-riot.vst3")
        versions = [lab.manifest["reference"], lab.current_version]
        labels = versions if versions[0] != versions[1] else [f"{versions[0]} reference", f"{versions[1]} candidate"]
    out = args.out
    rng = random.Random(args.seed)
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=lab.ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    out.mkdir(exist_ok=False, parents=True)
    listener = out/"listener"
    listener.mkdir()

    def process(x, settings, i):
        if args.probe:
            flags = probe.VARIANTS[labels[i]]
            y, _ = probe.run(args.probe.resolve(), x, settings, flags)
            latency = 66 if "wide" in flags.split() else 96
            module = probe_hash
        else:
            y, meta = lab.render_samples([reference, lab.current][i], x, settings, versions[i])
            latency = meta["latency"]
            module = lab.digest(Path(meta["path"]))
        return y, residual_db(x, y), latency, module

    entries, checks = [], []
    for path in args.input:
        x, rate = sf.read(path)
        if rate != lab.RATE or x.ndim != 1:
            raise ValueError(f"Expected mono 48 kHz input for {path.name}")
        dry = lab.measure(x)
        source = lab.digest(path)
        for effect in dict.fromkeys(args.effect or EFFECTS):
            depths = [55 if effect == "rasp" else 50] if args.initial else (args.depth or [50, 75, 100])
            for depth in dict.fromkeys(depths):
                values = [0, 0, 0, 0, 100*int(effect == "striking"), args.auto]
                values[EFFECTS[effect]] = depth
                renders = [dry]
                other = values.copy()
                if args.candidate_depth:
                    other[EFFECTS[effect]] = args.candidate_depth
                levels = []
                for i, controls in enumerate([values, other]):
                    if i and args.match_residual:
                        def candidate(setting):
                            settings = other.copy()
                            settings[EFFECTS[effect]] = setting
                            return process(x, settings, 1)

                        setting, y, level, latency, module = closest_depth(candidate, depth, levels[0])
                        other[EFFECTS[effect]] = setting
                    else:
                        y, level, latency, module = process(x, controls, i)
                    wet = lab.measure(y)
                    levels.append(level)
                    renders.append(wet)
                    checks.append(dict(source=source, version=labels[i], effect=effect,
                                       depth=controls[EFFECTS[effect]], latency=latency,
                                       module=module, residual_db=level, residual_gap_db=level-levels[0], **screen(dry, wet)))
                if args.match_residual and abs(levels[1]-levels[0]) > 1:
                    print(f"Residual mismatch over 1 dB for {path.name} {effect} {depth}")
                index = len(entries)
                case = out / str(index)
                case.mkdir()
                records = []
                for key, samples, raw in zip("D01", matched(renders), renders):
                    wav = case/f"{key}.wav"
                    sf.write(wav, samples, rate, subtype="PCM_24")
                    audio, _ = sf.read(wav)
                    level = lab.METER.integrated_loudness(audio)
                    peak = 20*np.log10(abs(lab.resample_poly(audio, 4, 1)).max())
                    records.append(dict(sha256=lab.digest(wav), gain_db=level-raw[1],
                                        lufs=level, peak_dbtp=peak))
                if np.ptp([r["lufs"] for r in records]) > .2 or max(r["peak_dbtp"] for r in records) > -1:
                    raise ValueError(f"Level matching failed in case {index}")
                entries.append(dict(index=index, singer=path.stem, source=source,
                                    effect=effect, depth=depth, kind="pair", residual_db=levels,
                                    controls=[values, other], renders=records))
    trials = list(entries)
    for kind in ("repeat", "identical"):
        trials.extend(dict(row, kind=kind) for row in rng.sample(entries, max(1, len(entries)//10)))
    rng.shuffle(trials)
    for number, row in enumerate(trials, 1):
        a = rng.randrange(2)
        b = a if row["kind"] == "identical" else 1-a
        row.update(trial=number, A=labels[a], B=labels[b])
        case = out / str(row["index"])
        parts = []
        for key in ("D", str(a), str(b)):
            samples, _ = sf.read(case/f"{key}.wav")
            end = None if args.seconds is None else round((args.start+args.seconds)*rate)
            chunk = samples[round(args.start*rate):end].copy()
            if len(chunk) < .35*rate:
                raise ValueError(f"Insufficient audio in {row['singer']}")
            fade = np.linspace(0, 1, 480)
            if args.start or args.seconds is not None:
                chunk[:480] *= fade
                chunk[-480:] *= fade[::-1]
            parts.extend([chunk, np.zeros(9600)])
        sf.write(listener/f"trial-{number:03d}.wav", np.concatenate(parts), rate, subtype="PCM_24")
    with (out/"screen.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=checks[0])
        writer.writeheader()
        writer.writerows(checks)
    key = dict(seed=args.seed, match_residual=args.match_residual, versions=labels, revision=revision, start=args.start, seconds=args.seconds,
               modules=[r["module"] for r in checks[:2]], trials=trials)
    (out/"key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    session = "votes-" + lab.digest(out/"key.json")[:16]
    page = page.replace("__COUNT__", str(len(trials))).replace("__SESSION__", session)
    (listener/"index.html").write_text(page, encoding="utf-8")
    print(f"{len(trials)} trials in {listener}. Keep the parent folder private.")


def read_votes(key, session, data):
    if data["session"] != session:
        raise ValueError("The votes belong to another session.")
    trials = key["trials"]
    if len(data["votes"]) != len(trials):
        raise ValueError("Finish the trials before opening the results.")
    pairs, repeats, identical = {}, [], []
    candidate = key["versions"][1]
    for row, vote in zip(trials, data["votes"]):
        if vote["trial"] != row["trial"]:
            raise ValueError("Trial numbers do not match.")
        pref = vote["preference"]
        scores = [int(vote[k]) for k in ("scoreA", "scoreB", "strengthA", "strengthB")]
        if pref not in ("A", "B", "Tie") or not all(0 <= v <= 10 for v in scores):
            raise ValueError(f"Invalid rating on trial {row['trial']}")
        if row["kind"] == "identical":
            identical.append(pref == "Tie")
            continue
        side = "A" if row["A"] == candidate else "B"
        label = vote["texture"].lower().split()[0]
        register = re.search(r"(?:^|_)(low|mid|high)(?:_|$)", row["singer"].lower())
        result = dict(index=row["index"], effect=row["effect"], depth=row["depth"],
                      register=register[1] if register else "unknown",
                      singer=row["singer"], label=label, hit=label == row["effect"] and min(scores[2:]) > 0,
                      score=int(vote["score"+side]),
                      baseline=int(vote["score"+("B" if side == "A" else "A")]),
                      matched=scores[2] == scores[3],
                      preference="Tie" if pref == "Tie" else row[pref])
        if row["kind"] == "repeat":
            repeats.append(result)
        else:
            pairs[row["index"]] = result
    print("Per take (preference, identification, matched intensity, reference and candidate scores)")
    for r in pairs.values():
        print(r["singer"], r["effect"], r["depth"], r["preference"], r["label"], r["matched"], r["baseline"], r["score"])
    print(f"Identical ties {sum(identical)}/{len(identical)}")
    for field in ("label", "preference"):
        same = sum(r[field] == pairs[r["index"]][field] for r in repeats)
        print(f"Repeated {field} agreement {same}/{len(repeats)}")
    return list(pairs.values())


def score(folder, votes_paths):
    key_path = folder/"key.json"
    key = json.loads(key_path.read_text(encoding="utf-8"))
    session = "votes-" + lab.digest(key_path)[:16]
    seen = set()
    pairs = []
    for path in votes_paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        digest = json.dumps(data["votes"], sort_keys=True)
        if digest in seen:
            raise ValueError(f"Duplicate responses in {path.name}")
        seen.add(digest)
        print(f"Listener {len(seen)}")
        pairs.extend(read_votes(key, session, data))
    reference, candidate = key["versions"]
    print(f"Raw median scores for {reference} and {candidate}. W/L/T requires a correct label and equal nonzero intensity.")
    for name, depth in sorted({(r["effect"], r["depth"]) for r in pairs}):
        group = [r for r in pairs if (r["effect"], r["depth"]) == (name, depth)]
        matched = [r["preference"] for r in group if r["matched"] and r["hit"]]
        failed = [r for r in group if not r["hit"]]
        counts = "/".join(str(matched.count(k)) for k in (candidate, reference, "Tie"))
        registers = {reg: median(r["score"] for r in group if r["register"] == reg)
                     for reg in sorted({r["register"] for r in group})}
        print(name, depth, "identified and audible", f"{len(group)-len(failed)}/{len(group)}",
              "medians", median(r["baseline"] for r in group), median(r["score"] for r in group),
              "W/L/T", counts, "failed labels or absent", len(failed),
              "candidate by register", registers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="*", type=Path)
    parser.add_argument("--score", type=Path, nargs="+", help="Score exported vote files against the existing --out folder")
    parser.add_argument("--probe", type=Path, help="Compare an offline variant with its baseline")
    parser.add_argument("--variant", help="Probe variant from research/vocal_probe.py")
    parser.add_argument("--against", default="baseline", help="Reference variant for --probe")
    parser.add_argument("--auto", type=int, default=0, choices=range(101), metavar="0..100")
    match = parser.add_mutually_exclusive_group()
    match.add_argument("--match-residual", action="store_true", help="Approximate equal dry-orthogonal energy")
    match.add_argument("--candidate-depth", type=int, choices=range(1, 101), metavar="1..100")
    parser.add_argument("--version", default=lab.vst.VERSION, help="Expected candidate version")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, default=lab.ROOT/"build/win/bin/whisky-and-cigars.vst3")
    parser.add_argument("--host", type=Path, default=lab.LAB/"whisky-and-cigars-host.exe")
    parser.add_argument("--seed", type=int, default=random.SystemRandom().getrandbits(52))
    parser.add_argument("--effect", action="append", choices=EFFECTS)
    parser.add_argument("--depth", type=int, action="append", choices=range(1, 101), metavar="1..100")
    parser.add_argument("--start", type=float, default=0.)
    parser.add_argument("--seconds", type=float, help="Limit playback, default is the full phrase")
    parser.add_argument("--initial", action="store_true", help="Rasp 55%, remaining textures 50%")
    args = parser.parse_args()
    if args.score:
        score(args.out, args.score)
        raise SystemExit
    if not args.input:
        parser.error("Provide at least one mono vocal file.")
    if args.initial and args.depth:
        parser.error("Choose --initial or --depth.")
    if args.start < 0 or (args.seconds is not None and args.seconds < .35):
        parser.error("Use a nonnegative start and at least 0.35 seconds.")
    if args.against != "baseline" and not args.probe:
        parser.error("--against requires --probe.")
    if bool(args.probe) != bool(args.variant):
        parser.error("Use --probe and --variant together.")
    if args.candidate_depth and (args.initial or len(args.depth or []) != 1 or len(args.effect or []) != 1):
        parser.error("Use a single --effect and --depth with --candidate-depth.")
    generate(args)
