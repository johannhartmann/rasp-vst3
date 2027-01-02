"""Sweep one texture at a time through the local native VST3 voice lab."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt
import soundfile as sf

import voice_lab as lab


EFFECTS = {"rasp": 0, "growl": 1, "creaking": 2, "melodic": 3, "striking": 3}
RATE = lab.RATE
HIGH = butter(4, 8000, fs=RATE, btype="highpass", output="sos")


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def db(value):
    return round(float(20*np.log10(max(1.e-10, value))), 3)


def pitch_warnings(dry, signal, f0, pitch):
    """Keep the original tracker warning, even when it bridges dry audio."""
    cents = np.abs(1200*np.log2(np.maximum(pitch, 1)/np.maximum(f0, 1)))
    voiced = f0 > 0
    flagged = voiced & ((cents > 50) | (pitch == 0))

    def longest(mask):
        bounds = np.flatnonzero(np.diff(np.r_[False, mask, False]))
        pairs = zip(bounds[::2], bounds[1::2])
        return max(pairs, key=lambda pair: pair[1]-pair[0], default=(0, 0))

    start, end = longest(flagged)
    # Praat centres the pitch grid on the recording. Compare the actual
    # host samples over 40 ms around each flagged centre before matching LUFS.
    # A pitch path can stay on a lower octave between two short accents.
    hop = RATE//100
    first = (len(dry)-(len(f0)-1)*hop)//2
    changed = np.zeros_like(flagged)
    for i in np.flatnonzero(flagged):
        centre = first+i*hop
        span = slice(max(0, centre-2*hop), centre+2*hop)
        changed[i] = not np.array_equal(dry[span].astype('f'), signal[span].astype('f'))
    left, right = longest(changed)
    count = int(voiced.sum())
    return dict(within=round(100*(1-float(flagged.sum())/count), 2) if count else None,
                lost=round(100*float(np.sum(voiced & (pitch == 0)))/count, 2) if count else None,
                longest_ms=int(end-start)*10,
                start_s=round((first+int(start)*hop)/RATE, 5) if end else None,
                unchanged_ms=int(np.sum(~changed[start:end]))*10,
                longest_changed_ms=int(right-left)*10)


def screen(source, current):
    signal, level, peak, pitch = current
    dry, _, _, f0 = source
    delta = signal - dry

    # Look for isolated sharp impulses added by processing. Use a 2 ms
    # neighbourhood to avoid calling continuous brightness a click.
    accel = np.abs(np.diff(delta, n=2))
    square = np.r_[0., np.cumsum(accel**2)]
    neighborhood = np.sqrt(np.maximum(0, (square[97:] - square[:-97])/97))
    strength = accel[48:-48]
    crest = strength / np.maximum(neighborhood, 1e-10)
    spikes = np.flatnonzero((crest > 7) & (strength > .01)) + 49
    changes = np.abs(np.diff(signal))
    return dict(lufs=round(float(level), 2), peak_dbtp=round(float(peak), 2),
                clipped=int(np.count_nonzero(abs(signal) >= 1)),
                delta_db=db(rms(delta)/rms(dry)), high_delta_db=db(rms(sosfilt(HIGH, delta))/rms(dry)),
                max_step_dbfs=db(changes.max()), step_s=round((int(changes.argmax())+1)/RATE, 5),
                spikes=len(spikes), spike_s=round(int(spikes[0])/RATE, 5) if len(spikes) else None,
                **pitch_warnings(dry, signal, f0, pitch))


def hot_input(source):
    return lab.measure(source[0] * (10**(-3/20) / np.max(abs(source[0]))))


def stress(path, voice, loud, effect):
    # Switch on sustained vowels as well as near consonants.
    control = EFFECTS[effect] + 1
    values = [0, 0, 0, 0, int(effect == "striking"), 0]
    for mode in ("full", "jumps"):
        events = [(0, i, v) for i, v in enumerate(values, 1)]
        if mode == "full":
            events[control-1] = (0, control, 1)
        else:
            times = (.61, .94, 1.53, 1.91, 2.71, 3.48, 4.65, 5.13, 5.64, 6.01, 7.24, 7.87)
            events.extend((round(t*RATE), control, 1-i%2) for i, t in enumerate(times))
        raw, _, _ = lab.vst.native(lab.current, loud[0], RATE, 128, events)
        mixed, _, _ = lab.vst.native(lab.current, loud[0], RATE, 128, events, mixed=True)
        sf.write(path/f"{effect}-{mode}.wav", raw, RATE, subtype="FLOAT")
        yield dict(voice=voice, effect=effect, mode=mode, **screen(loud, lab.measure(raw)),
                   block_delta=float(np.max(abs(raw-mixed))))


def reel(path, source, effect, rows):
    # Match the complete phrases first, then excerpt the same attack and
    # sustained note at each level to retain the original dynamics.
    target = min(-23., source[1]-source[2]-1.5, *(r["lufs"]-r["peak_dbtp"]-1.5 for r in rows))
    sections = []
    fade = np.linspace(0, 1, round(.008*RATE))
    for row in [None, *rows]:
        level, signal = source[1], source[0]
        if row:
            level = row["lufs"]
            signal, _ = sf.read(path/f"{effect}-{row['percent']}.wav")
        clip = signal[round(.4*RATE):round(2.4*RATE)] * 10**((target-level)/20)
        clip[:len(fade)] *= fade
        clip[-len(fade):] *= fade[::-1]
        sections.extend([clip, np.zeros(RATE//10)])
    sf.write(path/f"{effect}-steps.wav", np.concatenate(sections), RATE, subtype="PCM_24")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--bundle", type=Path, default=lab.ROOT/"build/win/bin/whisky-and-cigars.vst3")
    parser.add_argument("--host", type=Path, default=lab.LAB/"whisky-and-cigars-host.exe")
    parser.add_argument("--step", type=int, choices=[5, 10, 20, 25], default=10)
    parser.add_argument("--effect", action="append", choices=EFFECTS)
    parser.add_argument("--stress", action="store_true", help="Also test hot inputs and control jumps")
    parser.add_argument("--hot", action="store_true", help="Run the whole sweep at -3 dBFS input peak")
    args = parser.parse_args()
    lab.prepare(args.bundle, args.host)
    out = args.out or lab.ROOT/"build/voice-lab"/datetime.now().strftime("sweep-%Y%m%d-%H%M%S")
    out.mkdir(parents=True, exist_ok=False)
    print(out, flush=True)
    records, checks = [], []
    for voice, source in lab.dry.items():
        if args.stress or args.hot:
            loud = hot_input(source)
        if args.hot:
            source = loud
        path = out / voice
        path.mkdir()
        sf.write(path/"dry.wav", source[0], RATE, subtype="FLOAT")
        for effect in dict.fromkeys(args.effect or EFFECTS):
            start = len(records)
            for percent in range(args.step, 101, args.step):
                values = [0]*6
                values[EFFECTS[effect]] = percent
                values[4] = 100 if effect == "striking" else 0
                audio, meta = lab.render(lab.current, source[0], values, lab.vst.VERSION)
                row = dict(voice=voice, effect=effect, percent=percent, **screen(source, audio))
                row["block_delta"] = None
                if percent == 100:
                    events = [(0, i, v/100) for i, v in enumerate(values, 1)]
                    other, _, _ = lab.vst.native(lab.current, source[0], RATE, 128, events, mixed=True)
                    row["block_delta"] = float(np.max(abs(other-audio[0])))
                records.append(row)
                sf.write(path/f"{effect}-{percent}.wav", audio[0], RATE, subtype="FLOAT")
            reel(path, source, effect, records[start:])
            if args.stress:
                checks.extend(stress(path, voice, loud, effect))
            print(voice, effect, "done", flush=True)
    for name, rows in [("screen", records), ("stress", checks)]:
        if rows:
            with (out/f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=rows[0])
                writer.writeheader()
                writer.writerows(rows)
    (out/"run.json").write_text(json.dumps(dict(version=meta["version"],
        module=lab.digest(Path(meta["path"])), latency=meta["latency"], rate=RATE,
        block=128, step=args.step, hot=args.hot, stress=args.stress,
        sources={v:lab.manifest["files"][v+".wav"] for v in lab.dry}),
        indent=2), encoding="utf-8")
    if any(r["clipped"] or r["peak_dbtp"] >= 0 or r["block_delta"] for r in records + checks):
        raise SystemExit("Check overload or block-size differences in the CSV files")


if __name__ == "__main__":
    main()
