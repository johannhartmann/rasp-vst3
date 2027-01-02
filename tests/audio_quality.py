"""Measure private audio_capture.py renders and write a local offline listening report."""
import argparse
import base64
import csv
import json
from pathlib import Path

import numpy as np
import parselmouth
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import butter, sosfilt, stft

from audio_faults import automation_check, compression, db, defects, knee_test, peak_location, rms, spans
from calibrate_audio import calibrate

FAULTS = ("click", "plateau", "dropout", "pause", "overload", "block", "pitch", "true-peak", "zipper")
CVT = {"rasp": "B_Distortion", "growl": "D_Growl", "creaking": "A_Creaking",
       "striking": "C_Rattle", "melodic": "C_Rattle"}


def pitch(x, rate):
    return parselmouth.Sound(x, sampling_frequency=rate).to_pitch(
        time_step=.01, pitch_floor=77, pitch_ceiling=700).selected_array["frequency"]


def spectral(x, rate, f0):
    """Stable 80 ms windows anchored to the dry pitch. Report sidebands separately."""
    half = round(.04*rate)
    centres = []
    for i in range(4, len(f0)-4, 3):
        part = f0[i-4:i+5]
        if part.min() > 0 and np.ptp(part) < .05*f0[i]:
            centres.append((round(len(x)/2+(i-(len(f0)-1)/2)*rate/100), np.median(part)))
    if not centres:
        return dict(frames=0, harmonic=None, side=None, other=None)
    ix, notes = np.asarray(centres).T
    windows = x[ix.astype(int)[:, None]+np.arange(-half, half)]*np.hanning(half*2)
    bins = np.fft.rfftfreq(8192, 1/rate)
    keep = (bins >= 80) & (bins <= 5000)
    power = abs(np.fft.rfft(windows, 8192, axis=1)[:, keep])**2
    multiple = np.rint(bins[keep]/notes[:, None])
    diff = abs(bins[keep]-multiple*notes[:, None])
    carrier = (multiple >= 1) & (diff <= 23)
    side = (multiple >= 1) & (diff >= 32) & (diff <= 95)
    def percent(mask):
        return round(float(100*power[mask].sum()/max(power.sum(), 1.e-20)), 2)
    return dict(frames=len(centres), harmonic=percent(carrier), side=percent(side),
                other=percent(~(carrier | side)))


def high_band(x, rate):
    return sosfilt(butter(4, (4000, 9500), fs=rate, btype="bandpass", output="sos"), x)


def residual(x, y):
    return y-x*(y@x/max(x@x, 1.e-20))


def metrics(x, y, rate, f0):
    z = residual(x, y)
    f = pitch(y, rate)
    shift = (f0 > 0) & (abs(1200*np.log2(np.maximum(1, f)/np.maximum(1, f0))) > 50)
    i, j = max(spans(shift), key=lambda pair: pair[1]-pair[0], default=(0, 0))
    peak, pos = peak_location(y)
    return dict(**spectral(y, rate, f0), residual_db=db(rms(z)/rms(x)),
                high_db=db(rms(high_band(z, rate))/rms(x)), peak=peak, peak_at=pos,
                pitch_ms=int(10*(j-i)), pitch_at=int(len(x)/2+(i-(len(f0)-1)/2)*rate/100))


def encode(a):
    return base64.b64encode(a.tobytes()).decode("ascii")


def visuals(x, residual, rate):
    count = min(1800, len(x)//32)
    width = int(np.ceil(len(x)/count))
    def wave(y):
        frames = np.pad(y, (0, count*width-len(y))).reshape(count, width)
        return encode(np.clip(128+127*np.stack((frames.min(1), frames.max(1)), axis=1), 0, 255).astype("u1"))
    size = 1024 if rate > 48000 else 512
    # Short-time spectrum of the residual in absolute dBFS, 0 to 12 kHz.
    f, _, amps = stft(residual, fs=rate, nperseg=size, noverlap=size//2)
    a = abs(amps[f <= 12000])
    n = min(a.shape[1], 1200)
    step = int(np.ceil(a.shape[1]/n))
    a = np.maximum.reduceat(a, np.arange(0, a.shape[1], step), axis=1)
    image = np.clip((20*np.log10(a+1.e-10)+105)*2.8, 0, 255).astype("u1")
    return dict(wave=wave(x), residual=wave(residual), spectrum=encode(image), cols=image.shape[1])


def export_audio(out, row, tracks, rate):
    meter = pyln.Meter(rate)
    levels = {k: meter.integrated_loudness(v) for k, v in tracks.items()}
    gains = {k: 10**((-23-level)/20) if np.isfinite(level) else 1 for k, level in levels.items()}
    # A quiet difference signal is diagnostic only. Cap its gain at +18 dB.
    gains["residual"] = min(gains["residual"], 10**(.9))
    peaks = {"wet": row["current"]["peak"], "dry": row["dry"]["peak"]}
    if "previous" in row:
        peaks["previous"] = row["previous"]["peak"]
    for k in tracks.keys()-peaks.keys():
        peaks[k] = peak_location(tracks[k])[0]
    scale = min(1., .83/max(10**(peaks[k]/20)*gains[k] for k in tracks))
    for k, v in tracks.items():
        sf.write(out/f"{row['id']}-{k}.wav", v*(scale*gains[k]), rate, subtype="PCM_24")
    return {k: round(db(scale*g), 1) for k, g in gains.items()}


def evaluate(path, manifest, out, group):
    index, effect = path.stem.split("-")
    with np.load(path) as take:
        x, y = take["dry"].astype(float), take["wet"].astype(float)
        rate = int(take["rate"])
        row = dict(name=manifest["sources"][int(index)]["name"], effect=effect, rate=rate,
                   id=group+"-"+path.stem, seconds=len(x)/rate, latency=int(take["latency"]))
        tracks = dict(dry=x, wet=y, residual=residual(x, y))
        f0 = pitch(x, rate)
        row["dry"] = spectral(x, rate, f0)
        row["dry"]["peak"], row["dry"]["peak_at"] = peak_location(x)
        row["current"] = metrics(x, y, rate, f0)
        correction = None
        markers = []
        if "previous" in take:
            tracks["previous"] = take["previous"].astype(float)
            tracks["before"] = take["before"].astype(float)
            row["previous"] = metrics(x, tracks["previous"], rate, f0)
            row["limiter"], correction = knee_test(x, y, tracks["before"], rate)
        else:
            markers = take["event_frames"]
            row["blocks"] = take["block_errors"].tolist()
    found = defects(x, y, rate, correction)
    row["compression"] = compression(x, y)
    comp = row["compression"]
    if comp and comp["drop"] < -3 and comp["fraction"] > .8:
        found["compression"] = [comp["at"]]
    if len(markers):
        test = automation_check(x, y, markers, rate)
        row["automation_db"] = test["max_db"]
        found["zipper"] = test["points"]
    if row["current"]["peak"] >= 0:
        found["true-peak"] = [row["current"]["peak_at"]]
    if row["current"]["pitch_ms"] > 350:
        found["pitch"] = [row["current"]["pitch_at"]]
    if max(row.get("blocks", [0])) >= 1.e-6:
        found["block"] = [0]
    if row.get("limiter", {}).get("knee_samples"):
        found["max-knee"] = [row["limiter"]["knee_at"]]
    if "previous" in row:
        # Flag the loudest newly added high band for inspection. Brighter
        # texture alone is not proof of aliasing or loss of vocal identity.
        if row["current"]["high_db"] > row["previous"]["high_db"]+3:
            found["brighter"] = [int(np.argmax(abs(high_band(tracks["residual"], rate))))]
    events = []
    for kind, samples in found.items():
        for i in samples:
            nearest = int(min(markers, key=lambda a: abs(a-i))) if len(markers) else None
            offset = round(1000*(i-nearest)/rate, 3) if nearest is not None else None
            events.append(dict(kind=kind, sample=int(i), time=round(i/rate, 6), command_ms=offset,
                               level=round(db(abs(y[i]-x[i])), 1), alert=kind in FAULTS))
    row["events"] = sorted(events, key=lambda e: (not e["alert"], e["sample"]))
    row["controls"] = [round(int(i)/rate, 6) for i in markers]
    row["audio"] = export_audio(out, row, tracks, rate)
    row["plot"] = visuals(y, tracks["residual"], rate)
    print(path.stem, len(events), flush=True)
    return row


def references(folder):
    result = {}
    if folder:
        for label in sorted(set(CVT.values())):
            for singer in ("M", "F"):
                name = label+"_"+singer
                x, rate = sf.read(folder/(name+".wav"), always_2d=True)
                x = x.mean(axis=1)
                result[name] = spectral(x, rate, pitch(x, rate))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cvt", type=Path)
    parser.add_argument("--seed", type=int, default=90211)
    parser.add_argument("--additional", type=Path, action="append", default=[],
                        help="Include more captures of the same builds at the same depth")
    args = parser.parse_args()
    manifest = json.loads((args.folder/"manifest.json").read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=False)
    rows, sources, calibration = [], [], []
    for batch, folder in enumerate([args.folder, *args.additional]):
        run = json.loads((folder/"manifest.json").read_text(encoding="utf-8"))
        if (any(run[k] != manifest[k] for k in ("arch", "probe", "depth", "variant", "host"))
                or any(s["modules"] != manifest["sources"][0]["modules"] for s in run["sources"])):
            raise ValueError("Mismatched capture manifests")
        effects = run["effects"]+[f"auto{r}" for r in run["rates"]]
        for j, source in enumerate(run["sources"]):
            sources.append(dict(**source, batch=batch))
            for effect in effects:
                path = folder/f"{j}-{effect}.npz"
                rows.append(evaluate(path, run, args.out, str(batch)))
            calibration.append(folder/f"{j}-{run['effects'][-1]}.npz")
    manifest["sources"] = sources
    validation = calibrate(calibration, args.out/"calibration.csv", args.seed)
    alerts = sum(e["alert"] for r in rows for e in r["events"])
    minutes = sum(r["seconds"] for r in rows)/60
    failed = any(r["required"] and r["hits"] < .99*r["total"] for r in validation)
    report = dict(manifest=manifest, rows=rows, calibration=validation,
                  cvt=references(args.cvt), mapping=CVT, alerts=alerts, minutes=minutes,
                  calibration_failed=failed)
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    payload = json.dumps(report, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    (args.out/"index.html").write_text(page.replace("/*REPORT*/", payload), encoding="utf-8")
    for row in rows:
        del row["plot"]
    (args.out/"metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    with (args.out/"events.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames="id name kind sample time command_ms level alert".split())
        writer.writeheader()
        for row in rows:
            for e in row["events"]:
                writer.writerow(dict(id=row["id"], name=row["name"], **e))
    print(args.out/"index.html", alerts, "alerts", round(minutes, 2), "minutes")
    if alerts or failed:
        raise SystemExit("Review audio alerts or calibration misses in the saved report")


if __name__ == "__main__":
    main()
