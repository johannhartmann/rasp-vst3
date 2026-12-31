"""Private, level-matched blind trials using the same native host as voice_lab."""
import argparse
import csv
import json
from pathlib import Path
import random
from statistics import median

import numpy as np
import soundfile as sf

import voice_lab as lab
from voice_sweep import EFFECTS, screen


def matched(measurements):
    target = min(-23., *(z[1]-z[2]-1.5 for z in measurements))
    return [z[0]*10**((target-z[1])/20) for z in measurements]


def generate(args):
    lab.prepare(args.bundle, args.host, args.version)
    out = args.out
    rng = random.Random(args.seed)
    reference = lab.LAB / lab.manifest.get("bundle", "throat-riot.vst3")
    versions = [lab.manifest["reference"], lab.current_version]
    if versions[0] == versions[1]:
        raise ValueError("Use a reference with a different version to identify the pair.")
    out.mkdir(exist_ok=False, parents=True)
    entries, checks = [], []
    for path in args.input:
        x, rate = sf.read(path)
        if rate != lab.RATE or x.ndim != 1:
            raise ValueError(f"Expected mono 48 kHz input for {path.name}")
        dry = lab.measure(x)
        source = lab.digest(path)
        for effect in args.effect or EFFECTS:
            for depth in dict.fromkeys(args.depth or [50, 75, 100]):
                values = [0, 0, 0, 0, 100*int(effect == "striking"), 0]
                values[EFFECTS[effect]] = depth
                renders = [dry]
                for bundle, version in zip([reference, lab.current], versions):
                    wet, meta = lab.render(bundle, x, values, version)
                    renders.append(wet)
                    checks.append(dict(source=source, version=version, effect=effect,
                                       depth=depth, latency=meta["latency"],
                                       module=lab.digest(Path(meta["path"])), **screen(dry, wet)))
                index = len(entries)
                case = out / str(index)
                case.mkdir()
                for key, samples in zip("D01", matched(renders)):
                    sf.write(case/f"{key}.wav", samples, rate, subtype="PCM_24")
                entries.append(dict(index=index, singer=path.stem, source=source,
                                    effect=effect, depth=depth, kind="pair"))
    trials = list(entries)
    for kind in ("repeat", "identical"):
        trials.extend(dict(row, kind=kind) for row in rng.sample(entries, max(1, len(entries)//10)))
    rng.shuffle(trials)
    for number, row in enumerate(trials, 1):
        a = rng.randrange(2)
        b = a if row["kind"] == "identical" else 1-a
        row.update(trial=number, A=versions[a], B=versions[b])
        case = out / str(row["index"])
        parts = []
        for key in ("D", str(a), str(b)):
            samples, _ = sf.read(case/f"{key}.wav")
            chunk = samples[round(args.start*rate):round((args.start+args.seconds)*rate)].copy()
            if len(chunk) < .35*rate:
                raise ValueError(f"Insufficient audio in {row['singer']}")
            fade = np.linspace(0, 1, 480)
            chunk[:480] *= fade
            chunk[-480:] *= fade[::-1]
            parts.extend([chunk, np.zeros(9600)])
        sf.write(out/f"trial-{number:03d}.wav", np.concatenate(parts), rate, subtype="PCM_24")
    with (out/"screen.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=checks[0])
        writer.writeheader()
        writer.writerows(checks)
    key = dict(seed=args.seed, versions=versions, start=args.start, seconds=args.seconds,
               modules=[r["module"] for r in checks[:2]], trials=trials)
    (out/"key.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    session = "votes-" + lab.digest(out/"key.json")[:16]
    page = page.replace("__COUNT__", str(len(trials))).replace("__SESSION__", session)
    (out/"index.html").write_text(page, encoding="utf-8")
    print(f"{len(trials)} trials in {out}. Open index.html and save votes before opening key.json.")


def score(folder, votes_path):
    key_path = folder/"key.json"
    key = json.loads(key_path.read_text(encoding="utf-8"))
    data = json.loads(votes_path.read_text(encoding="utf-8"))
    if data["session"] != "votes-" + lab.digest(key_path)[:16]:
        raise ValueError("The votes belong to another session.")
    trials = key["trials"]
    if len(data["votes"]) != len(trials):
        raise ValueError("Finish the trials before opening the results.")
    pairs, repeats, identical = {}, [], []
    reference, candidate = key["versions"]
    for row, vote in zip(trials, data["votes"]):
        if vote["trial"] != row["trial"]:
            raise ValueError("Trial numbers do not match.")
        pref = vote["preference"]
        if row["kind"] == "identical":
            identical.append(pref == "Tie")
            continue
        side = "A" if row["A"] == candidate else "B"
        label = vote["texture"].lower().split()[0]
        result = dict(index=row["index"], effect=row["effect"], depth=row["depth"],
                      singer=row["singer"], label=label, hit=label == row["effect"],
                      score=int(vote["score"+side]),
                      baseline=int(vote["score"+("B" if side == "A" else "A")]),
                      matched=vote["strengthA"] == vote["strengthB"],
                      preference="Tie" if pref == "Tie" else row[pref])
        if row["kind"] == "repeat":
            repeats.append(result)
        else:
            pairs[row["index"]] = result
    print(f"Identical ties {sum(identical)}/{len(identical)}")
    for field in ("label", "preference"):
        same = sum(r[field] == pairs[r["index"]][field] for r in repeats)
        print(f"Repeated {field} agreement {same}/{len(repeats)}")
    print(f"Median scores for {reference} and {candidate}. W/L/T at equal perceived intensity only.")
    for name, depth in sorted({(r["effect"], r["depth"]) for r in pairs.values()}):
        group = [r for r in pairs.values() if (r["effect"], r["depth"]) == (name, depth)]
        matched = [r["preference"] for r in group if r["matched"]]
        counts = "/".join(str(matched.count(k)) for k in (candidate, reference, "Tie"))
        print(name, depth, "identified", f"{sum(r['hit'] for r in group)}/{len(group)}",
              "medians", median(r["baseline"] for r in group), median(r["score"] for r in group),
              "W/L/T", counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="*", type=Path)
    parser.add_argument("--score", type=Path, help="Score an exported vote file against the existing --out folder")
    parser.add_argument("--version", default=lab.vst.VERSION, help="Expected candidate version")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, default=lab.ROOT/"build/riot/bin/throat-riot.vst3")
    parser.add_argument("--host", type=Path, default=lab.LAB/"throat-riot-host.exe")
    parser.add_argument("--seed", type=int, default=random.SystemRandom().getrandbits(52))
    parser.add_argument("--effect", action="append", choices=EFFECTS)
    parser.add_argument("--depth", type=int, action="append", choices=[50, 75, 100])
    parser.add_argument("--start", type=float, default=0.)
    parser.add_argument("--seconds", type=float, default=4.)
    args = parser.parse_args()
    if args.score:
        score(args.out, args.score)
        raise SystemExit
    if not args.input:
        parser.error("Provide at least one mono vocal file.")
    if args.start < 0 or args.seconds < .35:
        parser.error("Use a nonnegative start and at least 0.35 seconds.")
    generate(args)
