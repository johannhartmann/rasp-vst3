"""Assemble the nine private, unprocessed vocal takes for the Windows host."""
from hashlib import sha256
from pathlib import Path

import numpy as np
import soundfile as sf

names = ('ah','emvd_high','emvd_low','female','high18','high24','high8','mid11','mid20')
samples = []
for name in names:
    path = Path('build/phrase-motion') / name / 'dry.wav'
    x, rate = sf.read(path, dtype='float32')
    if x.ndim != 1 or rate != 48000 or not len(x) or not np.isfinite(x).all():
        raise ValueError(f'Expected finite 48 kHz mono audio in {path}')
    samples.extend([x, np.zeros(rate, dtype='float32')])
data = np.concatenate(samples)
data.tofile('build/vocals.f32')
print(len(data)/48000, 'seconds, SHA-256', sha256(data.tobytes()).hexdigest())
