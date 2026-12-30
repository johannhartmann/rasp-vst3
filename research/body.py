"""Offline replay of the three accepted reference stages for the sustained Ah.

Pass examples/input/ahh.wav and an output directory. The reference tracker is
tuned to this roughly 167 Hz voiced take; it assumes one sustained vowel.
The symmetric filters and neighbouring-cycle templates use future samples.
"""

import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import ndimage, signal
from scipy.interpolate import CubicSpline
from scipy.io import wavfile


# Measured on the earlier C comparison take. Only these scalars affected the
# intrinsic stage. No samples from C are mixed into this signal.
PROBE_GAIN = 4.150390624353381
REFERENCE_EFFECT_RATIO = 0.23275417619938146
REFERENCE_LUFS = -16.52


def band(samples, low, high, rate):
    sos = signal.butter(4, [low, high], btype="bandpass", fs=rate, output="sos")
    return signal.sosfiltfilt(sos, samples)


def smoothstep(values):
    x = np.clip(values, 0, 1)
    return x * x * (3 - 2 * x)


def vocal_phase(dry, rate):
    carrier = signal.hilbert(band(dry, 100, 245, rate))
    cycles = np.unwrap(np.angle(carrier)) / (2 * np.pi)
    frequency = np.gradient(cycles) * rate
    # Bound unreliable estimates at the edges of the recording.
    return np.cumsum(np.clip(frequency, 135, 205)) / rate, np.abs(carrier)


def cycle_difference(samples, phase):
    shifts = np.arange(-7, 8)
    weights = np.exp(-0.5 * (shifts / 2.5) ** 2)
    neighbours = [np.interp(phase + shift, phase, samples) for shift in shifts]
    return samples - np.average(np.stack(neighbours), axis=0, weights=weights)


def integrated_loudness(samples, rate):
    result = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-nostdin", "-f", "f32le", "-ar", str(rate),
            "-ac", "1", "-i", "-", "-af", "loudnorm=print_format=json", "-f", "null", "-",
        ],
        input=samples.astype("<f4").tobytes(),
        stderr=subprocess.PIPE,
        check=True,
    )
    log = result.stderr.decode()
    stats, _ = json.JSONDecoder().raw_decode(log[log.rindex("{"):])
    loudness = float(stats["input_i"])
    if not np.isfinite(loudness):
        raise ValueError("The reference renderer needs a measurable voiced recording.")
    return loudness


def matched_pcm(samples, rate, target):
    audio = samples.copy()
    for _ in range(3):
        loudness = integrated_loudness(audio, rate)
        if abs(loudness - target) < 0.025:
            break
        audio *= 10 ** ((target - loudness) / 20)
    quantized = np.rint(audio * 32768)
    if np.min(quantized) < -32768 or np.max(quantized) > 32767:
        raise ValueError("Loudness matching exceeds PCM16 headroom.")
    return quantized.astype(np.int16)


def comparison_fade(pcm, rate):
    pcm = pcm.copy()
    length = round(0.004 * rate)
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.linspace(0, 1, length))
    pcm[:length] = np.rint(pcm[:length] * ramp).astype(np.int16)
    pcm[-length:] = np.rint(pcm[-length:] * ramp[::-1]).astype(np.int16)
    return pcm


def intrinsic_stage(dry, phase, magnitude, rate):
    indices = np.arange(len(dry))
    envelope = smoothstep(indices / (rate * 0.050)) * smoothstep((len(dry) - 1 - indices) / (rate * 0.050))
    voiced = smoothstep((ndimage.gaussian_filter1d(magnitude, rate * 0.005) - 0.025) / 0.065)
    irregular = cycle_difference(band(dry, 500, 3700, rate), phase)
    # The listening experiment saved the first probe as float32 before
    # matching the part that cannot be explained by a scalar dry gain.
    probe = (dry + PROBE_GAIN * (envelope * voiced * irregular)).astype(np.float32).astype(float)
    dry_gain = np.dot(dry, probe) / np.dot(dry, dry)
    difference = probe / dry_gain - dry
    probe_ratio = np.linalg.norm(difference) / np.linalg.norm(dry)
    if probe_ratio < 1e-12:
        raise ValueError("No measurable irregular excitation in the analysis band.")
    enhanced = dry + difference * (REFERENCE_EFFECT_RATIO / probe_ratio)
    return comparison_fade(matched_pcm(enhanced, rate, REFERENCE_LUFS), rate)


def render_body_stages(dry, sample_rate=48000):
    """Return intrinsic, edge and body listening renders as aligned PCM16 arrays.

    Input is normalized, floating-point, mono audio. The calibration and
    behaviour on unvoiced passages are specific to the included research take.
    """
    dry = np.asarray(dry, dtype=np.float64)
    if dry.ndim != 1 or dry.size < sample_rate // 2 or not np.isfinite(dry).all():
        raise ValueError("Expected finite normalized mono samples lasting at least half a second.")
    rate = sample_rate
    phase, magnitude = vocal_phase(dry, rate)
    anchor = intrinsic_stage(dry, phase, magnitude, rate)
    previous = anchor.astype(float) / 32768
    dry_listen = comparison_fade(matched_pcm(dry, rate, REFERENCE_LUFS), rate).astype(float) / 32768

    phase = phase - phase[0]
    points_per_cycle = 100
    grid = np.arange(np.ceil(phase[-1] * points_per_cycle) + 1) / points_per_cycle
    uniform = CubicSpline(phase, dry)(grid)

    def smooth_cycles(values, width):
        return ndimage.gaussian_filter1d(values, points_per_cycle * width, mode="nearest")

    def to_samples(values):
        return np.interp(phase, grid, values)

    orders = np.arange(1, 24)
    harmonics = []
    powers = []
    for order in orders:
        carrier = np.exp(2j * np.pi * order * grid)
        amplitude = 2 * smooth_cycles(uniform * carrier.conj(), 0.60)
        harmonics.append((amplitude * carrier).real)
        powers.append(np.abs(amplitude) ** 2)
    powers = np.asarray(powers)
    floor = 1e-10
    tilt = 10 * np.log10((powers[5:16].sum(0) + floor) / (powers[1:4].sum(0) + floor))
    detail = smooth_cycles(tilt, 0.38) - smooth_cycles(tilt, 6)
    inside = (grid > 12) & (grid < grid[-1] - 12)
    strength = max(0.65, np.percentile(np.abs(detail[inside]), 85))
    motion = np.tanh(detail / strength)

    # The accepted anchor already amplified irregularities in the mids.
    # Recover its dry gain in the fundamental band, then emphasize its texture.
    dry_low = band(dry_listen, 100, 260, rate)
    dry_gain = np.dot(dry_low, band(previous, 100, 260, rate)) / np.dot(dry_low, dry_low)
    mid = band(previous - dry_gain * dry_listen, 650, 2850, rate)
    focus = np.interp(orders, [1, 3, 4, 6, 9, 15, 20, 23], [0, 0, 0.24, 0.94, 1, 0.85, 0.25, 0])
    total_db = 10 * np.log10(powers.sum(0) + floor)
    weighted_partials = []
    for partial, power, weight in zip(harmonics, powers, focus):
        relative_db = 10 * np.log10(power + floor) - total_db
        local = smooth_cycles(relative_db, 0.4) - smooth_cycles(relative_db, 6)
        own_motion = np.tanh(local / max(1.0, np.percentile(np.abs(local), 85)))
        gain_db = weight * (1.1 + 4.1 * motion + 1.65 * own_motion)
        weighted_partials.append((10 ** (gain_db / 20) - 1) * partial)

    time = np.arange(len(dry)) / rate
    envelope = smoothstep(time / 0.040) * smoothstep((time[-1] - time) / 0.040)
    edge_delta = 0.63 * mid + dry_gain * to_samples(np.sum(weighted_partials, axis=0))
    edge = previous + envelope * edge_delta

    # Reinforce H1–H4 and the naturally changing lower excitation when the
    # measured upper-harmonic brightness is changing strongly.
    low_irregular = cycle_difference(band(dry, 215, 745, rate), phase)
    event = smooth_cycles(np.sqrt(smooth_cycles(motion * motion, 1.3)), 2.0)
    bottom, top = np.quantile(event, [0.1, 0.9])
    event = np.clip((event - bottom) / max(top - bottom, 1e-12), 0, 1)
    body_weights = [(4.55, 0.55), (4.05, 1.4), (3.65, 1.4), (1.25, 1.0)]
    weighted_low = []
    for partial, (average_db, event_db) in zip(harmonics, body_weights):
        weighted_low.append((10 ** ((average_db + event_db * event) / 20) - 1) * partial)
    body_delta = dry_gain * (to_samples(np.sum(weighted_low, axis=0))
                             + (2.6 + 1.4 * to_samples(event)) * low_irregular)
    body = edge + envelope * body_delta
    target = integrated_loudness(previous, rate)
    return {"intrinsic": anchor, "edge": matched_pcm(edge, rate, target),
            "body": matched_pcm(body, rate, target)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Reference mono WAV, e.g. examples/input/ahh.wav")
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    rate, samples = wavfile.read(args.input)
    if samples.dtype == np.int16:
        samples = samples.astype(float) / 32768
    elif not np.issubdtype(samples.dtype, np.floating):
        parser.error("Use a floating-point or PCM16 mono WAV.")
    stages = render_body_stages(samples, rate)
    args.output_directory.mkdir(parents=True, exist_ok=True)
    for name, audio in stages.items():
        wavfile.write(args.output_directory / f"{name}.wav", rate, audio)


if __name__ == "__main__":
    main()
