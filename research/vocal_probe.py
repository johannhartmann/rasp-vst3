"""Compare live source models with dry-synchronous traces. Private 48 kHz mono inputs only."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, hilbert, resample_poly, sosfilt, sosfiltfilt

RATE = 48000
COLUMNS = "pitch gate cycle roll divisor roll_hz raw_depth depth engagement pressure error speech polarity bend".split()
COLUMNS += "rasp_open growl_open strain accent f1_target f2_target f1_applied f2_applied".split()
COLUMNS += "focus expression active_rasp active_growl".split()
VARIANTS = {
    "baseline": "", "aligned": "align", "closure": "align obstruct",
    "half": "direct=.5", "linear": "direct=0", "source": "align obstruct direct=.25",
    "floor": "floor", "coupled": "coupled", "free55": "free hz=55",
    "free70": "free hz=70", "free85": "free hz=85", "memory": "memory",
    "wide": "wide", "cubic": "cubic", "wide-cubic": "wide cubic",
    "previous-rasp": "wide v2 previous-rasp", "v2": "wide v2",
    "v3": "wide v3", "grain": "wide v3 contacts=1", "roll": "wide v3 contacts=2 protect=.82",
    "catch": "wide v3 contacts=4", "chatter": "wide v3 contacts=8",
    "surge": "wide model surge", "warm": "wide model warm", "balance": "wide model balance",
    "feedback": "wide model feedback", "doublet": "wide model doublet",
    "cluster": "wide model balance cluster", "fixed": "wide model balance fixed",
    "split": "wide model split", "alignment": "wide model alignment",
    "landing": "wide model balance landing",
    "physics": "wide phonation",
    "pulse-body": "wide pulse-body",
    "articulation": "wide articulation",
    "preferred": "wide preferred",
    "rebound": "wide rebound",
    "follow-roll": "wide pulse-body follow-roll",
    "paired-catch": "wide pulse-body paired-catch",
    "valve-rattle": "wide pulse-body valve-rattle",
    "ease-hold": "wide pulse-body ease-hold",
    "excitation": "wide v2 excite sharp=1.18", "flat-source": "wide v2 excite",
    "resonant": "wide v2 body", "phrasing": "wide v2 phrase",
    "narrow": "model", "candidate": "wide model", "no-air": "wide model quiet",
    "hiss": "wide model stationary", "old-clock": "wide model original",
    "am-air": "wide model am-air",
    "effort": "effort", "half-random": "effort random=.5", "no-random": "effort random=0",
    "polarity": "polarity", "yin": "yin", "tilt": "wide v2 tilt",
    "shift3": "wide v2 shift=.03", "shift6": "wide v2 shift=.06",
    "filter": "shift=.06", "filter-only": "filter-only shift=.06",
    "damping": "damp=.22", "sustained": "sustain hz=77", "null": "filter-only",
}


def run(probe, x, values, flags, *, replay=None):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst, trace = (Path(tmp)/name for name in ("in", "out", "trace"))
        x.astype("f").tofile(src)
        options = flags.split()
        if replay is not None:
            path = Path(tmp)/"delta"
            replay.astype("f").tofile(path)
            options.append(f"replay={path}")
        subprocess.run([probe, src, dst, trace, *map(str, values), *options], check=True)
        y = np.fromfile(dst, "f")
        step = 2 if "wide" in flags.split() else 4
        columns = COLUMNS + (["source"] if "pulses" in options else [])
        data = np.fromfile(trace, "f").reshape(-1, len(columns))[:len(x[::step])]
    if len(y) != len(x) or len(data) != len(x[::step]) or not np.isfinite(y).all() or not np.isfinite(data).all():
        raise ValueError("Invalid probe output")
    return y, dict(zip(columns, data.T))


def db(x, ref):
    return float(10*np.log10(1.e-16+np.sum(x.astype(float)**2)/(np.sum(ref.astype(float)**2)+1.e-25)))


def modulation(signal, lo, hi):
    filtered = sosfilt(butter(3, (lo, hi), fs=RATE, btype="bandpass", output="sos"), signal)
    env = resample_poly(abs(hilbert(filtered)), 1, 48)
    spectrum = abs(np.fft.rfft((env-env.mean())*np.hanning(len(env))))
    f = np.fft.rfftfreq(len(env), .001)
    band = (f >= 30) & (f <= 200)
    peak = f[band][spectrum[band].argmax()]
    return float(peak), float(np.linalg.norm(spectrum[band])/(np.linalg.norm(spectrum)+1.e-12))


def shared_pulse(samples, start):
    """Measure a common envelope rate and its depth across bands on a held vowel."""
    i = round(start*1000)
    if i < 0 or i+250 > len(samples)*1000/RATE:
        raise ValueError("Select a complete 250 ms window.")
    window = np.hanning(250)
    bands = [(85, 870), (900, 1950), (2000, 3800), (3900, 7500)]
    envelopes = []
    for band in bands:
        filt = butter(3, band, fs=RATE, btype="bandpass", output="sos")
        amplitude = abs(hilbert(sosfiltfilt(filt, samples)))
        envelopes.append(resample_poly(amplitude, 1, 48)[i:i+250])
    means = np.asarray(envelopes) @ window / window.sum()
    # Ignore bands below -60 dB relative to the strongest envelope.
    valid = means > max(1.e-12, .001*max(means))
    if not valid.any():
        return None, [None]*len(bands)
    curves = np.asarray(envelopes)/np.maximum(means[:, None], 1.e-12)-1
    depth = 2*abs(np.fft.rfft(curves*window, 1000, axis=1))/window.sum()
    hz = 32 + int(np.sum(depth[valid, 32:104]**2, axis=0).argmax())
    return hz, [float(value) if ok else None for value, ok in zip(depth[:, hz], valid)]


def describe(x, y, d, rate):
    gate = d["gate"] > .8
    low = gate & (d["pitch"] < 140)
    wraps = np.flatnonzero((np.diff(d["cycle"]) < -.5) & gate[1:])+1
    depth = d["depth"] if np.any(d["depth"]) else d["raw_depth"]
    # Never join two pulses across a loss of voicing confidence.
    gaps = np.cumsum(~gate)
    adjacent = (np.diff(wraps) < .02*rate) & (np.diff(gaps[wraps]) == 0)
    def corr(a, b):
        if len(a) < 3 or min(a.std(), b.std()) < 1.e-7:
            return None
        return float(np.corrcoef(a, b)[0, 1])
    pulses = depth[wraps]
    # Compare phase-aligned *output*, not just the internal aperture.
    stride = RATE//rate
    closed = gate & (np.minimum(d["rasp_open"], d["growl_open"]) < .55)
    closure_corr = corr((y-x)[::stride][closed], x[::stride][closed])
    changes = np.diff(np.r_[False, pulses > .6, False])
    indices = np.flatnonzero(changes).reshape(-1, 2)
    groups = [end-start for start, end in indices if adjacent[start:end-1].all()]
    leading = np.flatnonzero(d["engagement"] > .5)
    result = dict(valid_s=gate.sum()/rate, low_s=low.sum()/rate,
                  clamped_s=(gate & (d["divisor"] == np.float32(3.08))).sum()/rate,
                  closure_corr=closure_corr, closed_ms=1000*closed.sum()/rate,
                  group_cycles=float(np.mean(groups)) if groups else None,
                  engaged_s=len(leading)/rate, onset_s=leading[0]/rate if len(leading) else None,
                  release_s=leading[-1]/rate if len(leading) else None,
                  clamp_s=(low & (d["divisor"] == np.float32(3.08))).sum()/rate,
                  effect_db=db(y-x, x), reconstruction_db=db(d["error"], d["speech"]),
                  pulse_corr=corr(pulses[:-1][adjacent], pulses[1:][adjacent]),
                  roll_hz=float(np.median(d["roll_hz"][gate])) if np.any(gate) else None,
                  switches=int(np.count_nonzero(np.diff(d["engagement"] > .5))))
    for name, lo, hi in [("body", 300, 1200), ("edge", 1200, 4000), ("air", 5200, 10000)]:
        result[name+"_hz"], result[name+"_mod"] = modulation(y, lo, hi)
        filt = butter(4, (lo, hi), fs=RATE, btype="bandpass", output="sos")
        result[name+"_db"] = db(sosfilt(filt, y-x), sosfilt(filt, x))
    return result


def phrase_windows(x, y, d, rate):
    """Report 80 ms windows at a 10 ms hop. Analyse audio independently of roll phase."""
    from scipy.signal import correlate
    size, hop = 3840, 480
    freq = np.fft.rfftfreq(8192, 1/RATE)
    window = np.hanning(size)
    for start in range(0, len(x)-size+1, hop):
        mid = (start+size//2)*rate//RATE
        gate = d["gate"][mid]
        hz = d["pitch"][mid]
        slope = d["gate"][mid+rate//40]-d["gate"][mid-rate//40]
        phase = ("onset" if slope > .3 else "release" if slope < -.3 else
                 "unvoiced" if gate < .5 else "glide" if d["bend"][mid] > .2 else "held")
        row = dict(time_s=(start+size//2)/RATE, section=phase, gate=float(gate),
                   internal_hz=float(hz), roll_hz=float(d["roll_hz"][mid]), dry_hz=None,
                   octave=None, half_grid_db=None, offset_hz=None, coherence=None,
                   third_grid_db=None, periodicity_db=None, harmonic_fraction=None)
        if gate > .5:
            # Pitch from the first strong autocorrelation peak of the dry
            # signal. Require two complete periods for the octave comparison.
            dry = x[start:start+size:4].astype(float)
            dry -= dry.mean()
            ac = correlate(dry, dry, mode="full", method="fft")[len(dry)-1:]
            ac /= np.arange(len(dry), 0, -1)
            peaks = np.flatnonzero((ac[1:-1] >= ac[2:]) & (ac[1:-1] > ac[:-2]))+1
            peaks = peaks[(peaks >= 17) & (peaks <= 207)]
            if len(peaks) and ac[peaks].max() > .53*ac[0]:
                lag = peaks[ac[peaks] >= ac[peaks].max()-.065*ac[0]][0]
                offset = (ac[lag-1]-ac[lag+1])/(2*(ac[lag-1]-2*ac[lag]+ac[lag+1]))
                f0 = 12000/(lag+offset)
                row["dry_hz"] = float(f0)
                wet = y[start:start+size].astype(float)
                def similarity(period):
                    n = round(period*4)
                    a, b = wet[:-n], wet[n:]
                    return np.dot(a, b)/max(np.linalg.norm(a)*np.linalg.norm(b), 1.e-20)
                periodicity = np.clip(similarity(lag+offset), 0, 1-1.e-10)
                row["octave"] = int(similarity(2*(lag+offset)) > periodicity+.02)
                row["periodicity_db"] = float(10*np.log10((periodicity+1.e-10)/(1-periodicity)))
                spectrum = np.fft.rfft(wet*window, 8192)
                centers = np.arange(f0, 4000, f0)
                step = freq[1]
                bins = np.rint(centers/step).astype(int)
                carrier = spectrum[bins]
                half = spectrum[np.rint((centers-f0/2)/step).astype(int)]
                row["half_grid_db"] = db(abs(half), abs(carrier))
                third = spectrum[np.rint((centers-f0/3)/step).astype(int)]
                row["third_grid_db"] = db(abs(third), abs(carrier))
                band = (freq > 50) & (freq < 4000)
                shared = abs(freq[band]-f0*np.rint(freq[band]/f0)) < min(.24*f0, 25)
                power = abs(spectrum[band])**2
                row["harmonic_fraction"] = float(power[shared].sum()/max(power.sum(), 1.e-20))
                # Joint upper sideband offset and carrier-relative phase.
                # Above half the pitch, use band envelopes instead.
                offsets = np.arange(5, int(min(200, f0/2)/step)+1)
                if len(offsets):
                    sides = spectrum[bins[:, None]+offsets]
                    cross = np.conj(carrier)[:, None]*sides
                    strength = abs(cross.sum(axis=0))
                    best = strength.argmax()
                    row["offset_hz"] = float(step*offsets[best])
                    row["coherence"] = float(strength[best]/max(abs(cross[:, best]).sum(), 1.e-20))
        for name in ("engagement", "pressure", "strain", "accent", "focus", "expression",
                     "active_rasp", "active_growl", "f1_target", "f2_target", "f1_applied", "f2_applied"):
            row[name] = float(d[name][mid])
        yield row


def transitions(folder, stem, x, y, d, rate):
    frames = list(phrase_windows(x, y, d, rate))
    with (folder/(stem+"-frames.csv")).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=frames[0])
        writer.writeheader()
        writer.writerows(frames)
    run_length = longest = 0
    for frame in frames:
        run_length = run_length+10 if frame["octave"] else 0
        longest = max(longest, run_length)
    return dict(longest_ms=longest, valid_frames=sum(f["octave"] is not None for f in frames))


def read(path):
    rate, x = wavfile.read(path)
    if rate != RATE or x.ndim != 1 or len(x) < RATE//2:
        raise ValueError(f"{path} requires at least 0.5 s of mono audio at 48 kHz")
    if x.dtype == np.uint8:
        x = (x.astype(float)-128)/128
    if x.dtype.kind == "i":
        x = x.astype(float)/(-float(np.iinfo(x.dtype).min))
    if not np.isfinite(x).all():
        raise ValueError(f"{path} contains nonfinite audio")
    return x.astype("f")


def controls():
    t = np.arange(2*RATE)/RATE
    for hz in (120, 156, 233, 267, 294, 370, 414, 450, 550, 700):
        yield str(hz), (.24*np.cos(2*np.pi*hz*t)+.06*np.cos(4*np.pi*hz*t)).astype("f")
    vibrato = 2*np.pi*450*t+2.5*np.sin(2*np.pi*5*t)
    yield "vibrato", (.24*np.cos(vibrato)+.06*np.cos(2*vibrato)).astype("f")
    phase = 2*np.pi*(156*t+38.5*t*t/2)
    yield "glide", (.22*np.cos(phase)+.1*np.cos(3*phase)).astype("f")
    x = .25*np.cos(2*np.pi*370*t)
    rate, depths = shared_pulse(x*(1+.25*np.cos(2*np.pi*55*t)), .75)
    assert rate == 55 and abs(depths[0]-.25) < .01
    assert shared_pulse(np.zeros_like(x), .75)[0] is None
    for hz in (77, 185):
        y = x*(1+.6*np.cos(2*np.pi*hz*t))
        assert abs(modulation(y, 100, 800)[0]-hz) < 1
        yield "am"+str(hz), y.astype("f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("inputs", nargs="*", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--variant", action="append", choices=VARIANTS)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--frames", action="store_true", help="Write per-transition measurements")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--pulse-at", type=float, metavar="SECONDS",
                        help="Measure the shared envelope pulse in a 250 ms vowel window")
    for knob, default in [("rasp", 55), ("growl", 50), ("creaking", None),
                          ("rattle", None), ("auto", 0)]:
        parser.add_argument("--"+knob, default=default, type=int, choices=range(101), metavar="0..100")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=False, parents=True)
    root = Path(__file__).resolve().parents[1]
    inputs = args.inputs or [root/"examples/input/ahh.wav"]
    takes = [(p.stem, read(p)) for p in inputs]
    if args.controls:
        takes.extend(controls())
    if len(set(name for name, _ in takes)) != len(takes):
        parser.error("Use inputs with distinct stems.")
    levels = dict(rasp=args.rasp, growl=args.growl, creaking=args.creaking, rattle=args.rattle)
    rows = []
    for name, x in takes:
        for variant in dict.fromkeys(args.variant or ["baseline", "candidate"]):
            flags = VARIANTS[variant]
            for index, (effect, depth) in enumerate(levels.items()):
                if depth is None:
                    continue
                values = [0, 0, 0, 0, 0, args.auto]
                values[index] = depth
                y, trace = run(args.probe.resolve(), x, values, flags)
                rate = 24000 if "wide" in flags.split() else 12000
                stem = f"{name}-{variant}-{effect}"
                rows.append(dict(take=name, effect=effect, variant=variant, rate=rate,
                                 input_sha256=sha256(x.tobytes()).hexdigest(),
                                 **describe(x, y, trace, rate)))
                if args.frames:
                    rows[-1].update(transitions(args.out, stem, x, y, trace, rate))
                if args.pulse_at is not None:
                    hz, depths = shared_pulse(y, args.pulse_at)
                    rows[-1].update(pulse_start_s=args.pulse_at, pulse_hz=hz,
                                    **dict(zip(("depth_85", "depth_900", "depth_2000", "depth_3900"), depths)))
                wavfile.write(args.out/(stem+".wav"), RATE, y)
                if args.trace:
                    np.savez_compressed(args.out/(stem+".npz"), **trace)
    with (args.out/"results.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    try:
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        revision = "unknown"
    (args.out/"run.json").write_text(json.dumps(dict(revision=revision, rate=RATE, variants=VARIANTS,
            probe=sha256(args.probe.read_bytes()).hexdigest(), depth=dict(levels, auto=args.auto)), indent=2))
