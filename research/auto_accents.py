"""Screen for renewed emphasis on held vowels. No audio output or plug-in changes."""
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from scipy.signal import lfilter
import soundfile as sf

from motion_accents import GESTURES


def meters(probe, x):
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp)/'dry.f32', Path(tmp)/'meters.f32'
        x.astype('f').tofile(src)
        subprocess.run([probe, src, dst], check=True)
        return np.fromfile(dst, 'f').reshape(len(x), 3)


def envelope(power, ms):
    pole = np.exp(-1/ms)
    return 10*np.log10(1e-10 + lfilter([1-pole], [1, -pole], power))


def candidates(x, data, threshold):
    # One decision per completed millisecond. Only past and current data.
    n = len(x)//48
    gate = data[:n*48, 0].reshape(n, 48).mean(axis=1)
    power = np.mean(x[:n*48].reshape(n, 48)**2, axis=1)
    level = envelope(power, 35)
    ref = envelope(power, 350)
    held = consecutive = 0
    last = -400
    events = []
    for i in range(n):
        held = held+1 if gate[i] >= .5 else 0
        if held >= 450 and level[i] - max(ref[i], level[i-150]) > threshold:
            consecutive += 1
            if consecutive == 30 and i-last >= 400:
                last = i
                events.append((i+1)/1000)
        else:
            consecutive = 0
    return events


def main(probe):
    paths = sorted(Path('build/phrase-motion').glob('*/dry.wav'))
    if not paths:
        sys.exit('No dry takes. See research/PHRASE_MOTION.md.')
    counts = {2: 0, 3.5: 0, 5: 0}
    for path in paths:
        x, rate = sf.read(path)
        assert rate == 48000 and x.ndim == 1
        name = path.parent.name
        variants = {name: x}
        if name == 'ah':
            ramp = np.interp(np.arange(len(x))/rate, [1.15, 1.30, 1.65, 1.85], [0, 1, 1, 0])
            for db in (3, 6, 9):
                variants[f'swell+{db}'] = x*10**(db*ramp/20)
            variants['quieter'] = x*.25
            variants['quieter+9'] = variants['swell+9']*.25
        for label, signal in variants.items():
            data = meters(probe, signal)
            events = {db: candidates(signal, data, db) for db in counts}
            print(label, events)
            if label == name:
                for db in counts:
                    counts[db] += len(events[db])
            windows = [(a, b) for _, a, b, *_ in GESTURES.get(label, [])]
            if name == 'ah':
                windows.append((1.30, 1.45))
            for a, b in windows:
                fixed, rasp, growl = data[round(a*rate):round(b*rate)].mean(0, dtype=float)
                print(f'  {a:.2f}-{b:.2f}s  fixed {fixed:.3f}  R {rasp:.3f}  G {growl:.3f}')
    print(f'{len(paths)} original takes', counts)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python research/auto_accents.py PATH_TO_AUTO_METERS')
    main(Path(sys.argv[1]).resolve())
