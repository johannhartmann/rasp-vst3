"""End-to-end VST3 signal tests. Requires numpy, scipy and pedalboard."""
import argparse
import sysconfig
from pathlib import Path

import numpy as np
from pedalboard import load_plugin
from scipy.signal import butter, sosfilt


def vowel(sample_rate, pitch, seconds=2):
    """Band-limited pulse train with a fixed vowel envelope and known periodicity."""
    t = np.arange(round(seconds * sample_rate)) / sample_rate
    signal = np.zeros_like(t)
    for harmonic in range(1, int(5200 / pitch) + 1):
        f = harmonic * pitch
        envelope = 0.18 + sum(gain / (1 + ((f - centre) / width)**2)
                              for centre, width, gain in [(740, 100, 4), (1170, 130, 3), (2520, 175, 2)])
        signal += envelope * np.cos(2 * np.pi * f * t) / harmonic**0.9
    return (0.32 * signal / np.max(np.abs(signal))).astype('float32')


def pedalboard_path(bundle):
    # Pedalboard 0.9.26 tests existsAsFile() when scanning a Windows VST3.
    # Steinberg's validator checks the complete bundle in a separate CI step.
    if bundle.is_dir() and sysconfig.get_platform().startswith('win'):
        platform_dirs = {'win-amd64': 'x86_64-win', 'win-arm64': 'arm64-win'}
        module = bundle / 'Contents' / platform_dirs[sysconfig.get_platform()] / bundle.name
        if not module.is_file():
            raise FileNotFoundError(f'Missing VST3 module for this Python host: {module}')
        return module
    return bundle


def render(bundle, samples, rate, amount, block=128):
    plugin = load_plugin(str(bundle))
    plugin.rasp = float(amount)
    return plugin(samples, rate, buffer_size=block).flatten()


def db_ratio(value, reference):
    return float(10 * np.log10(value / reference)) if value > 0 else -np.inf


def band_measure(samples, rate, pitch):
    # Middle one second. Measure groups of narrow frequency bands centred
    # on thirds of F0, excluding the existing integer harmonics.
    segment = samples[rate // 2:rate // 2 + rate]
    spectrum = np.abs(np.fft.rfft(segment * np.hanning(len(segment))))**2
    energy = [0., 0.]
    for third in range(1, int(3 * 2800 / pitch)):
        centre = round(third * pitch / 3)
        energy[int(third % 3 != 0)] += spectrum[max(0, centre-4):centre+5].sum()
    return db_ratio(energy[1], energy[0])


def check(bundle):
    block = 128
    for rate in [44100, 48000, 96000]:
        for pitch in [120, 240, 450]:
            dry = vowel(rate, pitch)
            bypass = render(bundle, dry, rate, 0, block)
            assert np.array_equal(bypass, dry), f'Dry null failed at {rate} Hz'
            outputs = [render(bundle, dry, rate, knob, block) for knob in [40, 100]]
            assert all(np.isfinite(y).all() for y in outputs)
            mid, high = [band_measure(y, rate, pitch) for y in outputs]
            # Threshold for detecting a secondary pulse family in this fixture.
            # This is not a perceptual threshold for vocal growl.
            assert high > -38 and high > mid + 3, (rate, pitch, mid, high)
            print(f'{rate:5} Hz | input {pitch:3} Hz | noninteger third partials, '
                  f'relative to integer harmonics: {mid:6.1f} dB at 40%, {high:6.1f} dB at 100%')
        silence = np.zeros(rate, dtype=np.float32)
        assert np.array_equal(render(bundle, silence, rate, 100), silence)
        rng = np.random.default_rng(2026)
        fricative = sosfilt(butter(4, 4200, btype='highpass', fs=rate, output='sos'),
                            rng.normal(0, 0.08, size=rate)).astype('float32')
        noise_out = render(bundle, fricative, rate, 100)
        noise_diff = db_ratio(np.sum((noise_out-fricative)**2), np.sum(fricative**2))
        assert noise_diff < -45, noise_diff
        # A fricative after a held vowel catches stale voicing decisions.
        sequence = np.concatenate([vowel(rate, 180, seconds=0.5), fricative, silence])
        seq_out = render(bundle, sequence, rate, 100)
        noise_region = slice(rate // 2 + round(rate * 0.035), 3 * rate // 2)
        error = seq_out[noise_region] - sequence[noise_region]
        tail_db = db_ratio(np.sum(error**2), np.sum(sequence[noise_region]**2))
        assert tail_db < -40, tail_db
        assert np.max(np.abs(seq_out[-rate // 4:])) < 1.e-7
        print(f'{rate:5} Hz | difference/input: isolated fricative {noise_diff:.1f} dB, '
              f'fricative after a voiced vowel (from 35 ms): {tail_db:.1f} dB')
    probe = vowel(48000, 240)
    out_a = render(bundle, probe, 48000, 100, 32)
    out_b = render(bundle, probe, 48000, 100, 1024)
    assert np.max(np.abs(out_a - out_b)) < 1e-5, 'Unexpected block-size dependence'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path, help='Path to a VST3 bundle built for this computer')
    plugin_path = pedalboard_path(parser.parse_args().bundle.resolve())
    print(f'Rendering through {plugin_path}', flush=True)
    check(plugin_path)
