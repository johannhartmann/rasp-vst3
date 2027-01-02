"""Compare microphone modulation with synchronized area and contact measures.

Traser et al. (2025), CC BY 4.0, https://doi.org/10.6084/m9.figshare.29510946.v1
Read the original ZIP in place. Do not execute bundled code or export recordings.
"""
import argparse
import csv
from io import BytesIO
from math import gcd
from zipfile import ZipFile

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

from vocal_probe import RATE, shared_pulse


def peak(samples, rate, lo, hi):
    window = np.hanning(len(samples))
    power = abs(np.fft.rfft(window*(samples-samples.mean()), rate))**2
    return lo + int(power[lo:hi+1].argmax())


def measure(archive, effect, note):
    # Both note folders in the study repeat the entire glide.
    prefix = f"ESM2/data/{effect}/{note}/{effect}-"
    tracks = [wavfile.read(BytesIO(archive.read(prefix+key+"_glide.wav")))
              for key in ("hsdi_audio", "hsdi_saw", "iEGG")]
    rate = tracks[0][0]
    if len({(r, x.shape) for r, x in tracks}) != 1:
        raise ValueError("Misaligned input traces")
    audio, area, egg = (x for _, x in tracks)
    div = gcd(RATE, rate)
    mic = resample_poly(audio, RATE//div, rate//div)
    for i in range(rate//4, len(audio)-rate//4+1, rate//4):
        span = slice(i, i+rate//4)
        # 25 ms margins reduce filtering errors at the window boundaries.
        offset = round(i*RATE/rate)
        hz, depth = shared_pulse(mic[offset-RATE//40:offset+11*RATE//40], .025)
        tissue = peak(area[span], rate, 30, 550)
        slow = peak(area[span], rate, 32, 103)
        contact = peak(egg[span], rate, 110, 540)
        # Keep the strong higher harmonic visible. An in-band maximum
        # exists even without real secondary motion (e.g. Distortion).
        lead = peak(audio[span], rate, max(110, contact-12), contact+12)
        yield dict(effect=effect, start=i/rate, mic_hz=hz, area_hz=tissue, area_slow_hz=slow,
                   egg_peak_hz=contact, mic_near_contact_hz=lead,
                   error_hz=abs(hz-tissue) if hz is not None else None,
                   depth=max((v for v in depth if v is not None), default=None))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("out")
    args = parser.parse_args()
    with ZipFile(args.archive) as archive, open(args.out, "w", newline="", encoding="utf-8") as file:
        rows = [row for effect, note in (("Growl", "Eb3"), ("Rattle", "Eb4"), ("Distortion", "A3"))
                for row in measure(archive, effect, note)]
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
