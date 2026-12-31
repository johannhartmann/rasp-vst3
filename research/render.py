"""Reproduce the two current listening comparisons from the project's original Ah."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from body import render_body_stages
from grain import render_full_voice, render_low_grain


HERE = Path(__file__).resolve().parent
DRY_TAKE = HERE.parent / "examples" / "input" / "ahh.wav"
LOW_COMPARISON = "throat-riot-Ah-Low-Grain.wav"
FULL_COMPARISON = "throat-riot-Ah-Full-Edge.wav"


def pcm16(samples):
    if not np.all(np.isfinite(samples)) or np.max(np.abs(samples)) >= 1:
        raise ValueError("The audio cannot be written as unclipped signed PCM16.")
    return np.rint(samples * 32768).astype(np.int16)


def isolate_low(take, rate):
    """Apply the same linear-phase 560–630 Hz low-pass to both solo controls."""
    padding = 8192
    padded = np.pad(take.astype(float) / 32768, padding)
    frequency = np.fft.rfftfreq(len(padded), 1 / rate)
    position = np.clip((frequency - 560) / 70, 0, 1)
    taper = 0.5 + 0.5 * np.cos(np.pi * position)
    filtered = np.fft.irfft(np.fft.rfft(padded) * taper, n=len(padded))[padding:-padding]
    fade = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, round(0.008 * rate)))
    filtered[:len(fade)] *= fade
    filtered[-len(fade):] *= fade[::-1]
    return pcm16(filtered)


def comparison(takes, rate):
    silence = np.zeros(round(0.22 * rate), dtype=np.int16)
    parts = [takes[0]]
    for take in takes[1:]:
        parts.extend((silence, take))
    return np.concatenate(parts)


def verify(reference_name, actual, rate, section=None):
    original_rate, expected = wavfile.read(HERE / "listening" / reference_name)
    if section is not None:
        start = section * (len(actual) + round(0.22 * rate))
        expected = expected[start:start + len(actual)]
    if original_rate != rate or expected.shape != actual.shape or expected.dtype != np.int16:
        raise ValueError(f"{reference_name} has a different audio format.")
    deviation = np.max(np.abs(actual.astype(np.int32) - expected.astype(np.int32)))
    if deviation > 1:
        raise ValueError(f"{reference_name} differs by up to {deviation} PCM16 steps.")
    print(f"{reference_name}: maximum difference {deviation} PCM16 step(s)")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for generated WAVs")
    parser.add_argument("--verify", action="store_true", help="compare with the committed WAVs")
    args = parser.parse_args()
    if args.out.resolve() == (HERE / "listening").resolve():
        parser.error("Choose a separate output directory to keep the listening references.")
    rate, dry = wavfile.read(DRY_TAKE)
    stages = render_body_stages(dry, rate)
    body = stages["body"]
    accepted = pcm16(render_low_grain(dry, body, rate))
    low, carry = render_full_voice(dry, body, accepted, rate)
    low_mix = comparison([body, accepted, isolate_low(body, rate), isolate_low(accepted, rate)], rate)
    full_mix = comparison([accepted, pcm16(low), pcm16(carry)], rate)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, mix in [(LOW_COMPARISON, low_mix), (FULL_COMPARISON, full_mix)]:
        wavfile.write(args.out / name, rate, mix)
    if args.verify:
        verify("throat-riot-Ah-Vocal-Texture.wav", stages["intrinsic"], rate, section=3)
        verify("throat-riot-Ah-Edge-and-Body.wav", stages["edge"], rate, section=1)
        verify("throat-riot-Ah-Edge-and-Body.wav", body, rate, section=2)
        verify(LOW_COMPARISON, low_mix, rate)
        verify(FULL_COMPARISON, full_mix, rate)


if __name__ == "__main__":
    main()
