"""Offline harmonic redistribution used in the approved Ah listening comparisons.

These are research renders for a single sustained low/mid-register voice. The
pitch range is calibrated to the reference vowel. Audio is mono; the caller
supplies the sample rate and aligned recordings. Results are float32 samples
in the original time coordinates. No file access or loudness matching occurs.
"""

import numpy as np
from scipy import signal


_ENVELOPE_STRIDE = 24
_ACCEPTED_DEPTHS = (4.6, 6.8, 5.8)
_FULL_DEPTHS = (6.5, 9.5, 8.0)


def _samples(audio):
    audio = np.asarray(audio)
    if audio.ndim != 1 or not audio.size:
        raise ValueError('Expected a nonempty mono audio array.')
    if np.issubdtype(audio.dtype, np.signedinteger):
        audio = audio.astype(np.float64) / (float(np.iinfo(audio.dtype).max) + 1)
    elif np.issubdtype(audio.dtype, np.floating):
        audio = audio.astype(np.float64, copy=False)
    else:
        raise TypeError('Expected normalized floating-point samples or signed PCM.')
    if not np.isfinite(audio).all():
        raise ValueError('Audio must contain only finite samples.')
    return audio


def _smoothstep(value):
    v = np.clip(value, 0, 1)
    return v*v*(3-2*v)


def _bandpass(values, low, high, rate, order=3):
    sos = signal.butter(order, (low, high), fs=rate, btype='bandpass', output='sos')
    return signal.sosfiltfilt(sos, values, axis=-1)


def _normalize_motion(values):
    # The reference discards 100 ms at each end at its 2 kHz envelope rate.
    calibration = values[..., 200:-200] if values.shape[-1] > 400 else values
    scale = np.percentile(np.abs(calibration), 84, axis=-1, keepdims=True)
    return np.tanh(values / np.maximum(scale, .12))


def _balanced_gains(power, motion_db, iterations, floor):
    """Keep each partial's mean power and each frame's total power."""
    modified = power * 10**(motion_db / 10)
    partial_totals = power.sum(axis=1)
    frame_totals = power.sum(axis=0)
    for _ in range(iterations):
        modified *= (partial_totals / np.maximum(modified.sum(axis=1), floor))[:, None]
        modified *= (frame_totals / np.maximum(modified.sum(axis=0), floor))[None, :]
    return np.sqrt(modified / np.maximum(power, 1e-20))


class _Analysis:
    def __init__(self, dry, body, sr):
        dry = _samples(dry)
        self.body = _samples(body)
        if dry.shape != self.body.shape:
            raise ValueError('The dry and body recordings must be sample-aligned and equal in length.')
        if not np.isfinite(sr) or sr / _ENVELOPE_STRIDE <= 130:
            raise ValueError('The decimated sample rate must exceed twice the 65 Hz envelope cutoff.')
        self.sr = sr
        self.env_rate = sr / _ENVELOPE_STRIDE
        self.index = np.arange(len(dry))
        self.selected = self.index[::_ENVELOPE_STRIDE]
        if self.selected.size < 22:
            raise ValueError('Too few envelope samples for zero-phase bandpass filtering.')

        # Instantaneous pitch phase shared by all carriers and both renders.
        fundamental = signal.hilbert(_bandpass(dry, 100, 242, sr, order=4))
        frequency = np.gradient(np.unwrap(np.angle(fundamental))) * sr / (2*np.pi)
        self.phase = np.cumsum(np.clip(frequency, 130, 200)) * 2*np.pi / sr
        self.env_lowpass = signal.butter(5, 65, fs=self.env_rate, output='sos')
        self.low_partials = self.partials(self.body, range(1, 4))
        source = self.partials(dry, range(1, 16))
        source_power = np.abs(source)**2 + 1e-12

        low_db = 10*np.log10(source_power[:3] / source_power[:3].sum(axis=0))
        upper_db = 10*np.log10(source_power[5:15].sum(axis=0) / source_power[2:5].sum(axis=0))
        low_motion = _normalize_motion(_bandpass(low_db, 16, 46, self.env_rate))
        upper_motion = _normalize_motion(_bandpass(upper_db, 17, 45, self.env_rate))
        self.low_motion = .78*low_motion + np.array([-.32, .38, .29])[:, None]*upper_motion

        start = _smoothstep(self.selected / (sr*.050))
        end = _smoothstep((len(dry)-1-self.selected) / (sr*.055))
        self.envelope = start * end * _smoothstep((np.abs(source[0])-.025) / .07)
        self.audio_fade = (_smoothstep(self.index / (sr*.037))
                           * _smoothstep((len(dry)-1-self.index) / (sr*.045)))

    def partials(self, audio, orders):
        """Demodulate the original partials into low-rate complex amplitudes."""
        tracks = []
        for order in orders:
            demodulated = 2*audio*np.exp(-1j*order*self.phase)
            downsampled = signal.resample_poly(demodulated, 1, _ENVELOPE_STRIDE)
            tracks.append(signal.sosfiltfilt(self.env_lowpass, downsampled))
        return np.asarray(tracks)

    def difference(self, partials, gains, orders, limits):
        """Return the band-limited change; the original voice passes separately."""
        result = np.zeros_like(self.body)
        for track, gain, order in zip(partials, gains, orders):
            value = (gain-1)*track
            envelope = (np.interp(self.index, self.selected, value.real)
                        + 1j*np.interp(self.index, self.selected, value.imag))
            result += np.real(envelope*np.exp(1j*order*self.phase))
        result *= self.audio_fade
        margin = 8192
        padded = np.pad(result, (margin, margin))
        hz = np.fft.rfftfreq(len(padded), 1/self.sr)
        low, low_width, high, high_width = limits
        mask = _smoothstep((hz-low)/low_width) * _smoothstep((high-hz)/high_width)
        return np.fft.irfft(np.fft.rfft(padded)*mask, n=len(padded))[margin:-margin]

    def low_grain(self, depths):
        depths = np.asarray(depths, dtype=np.float64)
        if depths.shape != (3,) or not np.isfinite(depths).all():
            raise ValueError('Specify three finite depths, one per low partial.')
        movement = self.low_motion * depths[:, None] * self.envelope
        gains = _balanced_gains(np.abs(self.low_partials)**2, movement, 24, 1e-14)
        return self.body + self.difference(self.low_partials, gains, range(1, 4), (106, 32, 677, 70))

    def carry_difference(self, accepted):
        bank = self.partials(accepted, range(1, 10))
        power = np.abs(bank)**2
        low_change = 10*np.log10((power[:3]+1e-10) / (np.abs(self.low_partials)**2+1e-10))
        low_change = _bandpass(low_change, 15, 51, self.env_rate)
        contrasts = np.array([low_change[2]-low_change[0], low_change[1]-low_change[0]])
        interior = (self.selected > .080*self.sr) & (self.selected < len(accepted)-.080*self.sr)
        calibration = contrasts[:, interior] if interior.any() else contrasts
        scale = np.percentile(np.abs(calibration), 84, axis=-1, keepdims=True) + 1e-8
        gestures = np.tanh(.94 * (contrasts / scale))

        # H4–H9 follow the measured H3/H1 and H2/H1 contrasts in complementary groups.
        profile = np.array([-.96, -.75, -.10, .96, .80, .35])[:, None]
        secondary = np.array([.08, -.32, -.50, .10, .55, .42])[:, None]
        target = profile*gestures[0] + secondary*gestures[1]
        mid_power = power[3:9]
        original = 10*np.log10((mid_power+1e-10) / (mid_power.sum(axis=0)+1e-10))
        old_motion = _bandpass(original, 15, 51, self.env_rate)
        movement = (5.5*target - .30*np.clip(old_motion, -4, 4)) * self.envelope
        gains = _balanced_gains(mid_power, movement, 25, 1e-16)
        return self.difference(bank[3:9], gains, range(4, 10), (580, 58, 1715, 120))


def render_low_grain(dry, body, sr, depths=_ACCEPTED_DEPTHS):
    """Render H1–H3 grain on the body take, guided by the aligned dry take.

    Default depths reproduce take 2 of throat-riot-Ah-Low-Grain.wav. Input integers
    are interpreted as signed PCM, while floating-point inputs use ordinary
    full-scale audio units. Returns a mono float32 array before PCM encoding.
    """
    return _Analysis(dry, body, sr).low_grain(depths).astype(np.float32)


def render_full_voice(dry, body, accepted, sr):
    """Return the stronger low-grain and full-voice renders (both float32).

    Pass the actual accepted low-grain take including its PCM rounding. The
    low result adds only the change in depth to that reference. The full result
    also transfers its low harmonic balance gestures into harmonics 4–9.
    """
    accepted = _samples(accepted)
    analysis = _Analysis(dry, body, sr)
    if accepted.shape != analysis.body.shape:
        raise ValueError('The accepted take must be aligned with the dry and body recordings.')
    low = accepted + (analysis.low_grain(_FULL_DEPTHS) - analysis.low_grain(_ACCEPTED_DEPTHS))
    full = low + analysis.carry_difference(accepted)
    return low.astype(np.float32), full.astype(np.float32)
