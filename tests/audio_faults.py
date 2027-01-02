"""Offline checks for a latency-compensated mono dry/wet pair. All locations are samples."""
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import firwin, lfilter, resample_poly


def db(x):
    return float(20*np.log10(max(1.e-12, float(x))))


def rms(x):
    return np.sqrt(np.mean(np.square(x, dtype=float)))


def spans(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def cluster(indices, distance, strength=None):
    if not len(indices):
        return []
    groups = np.split(indices, np.flatnonzero(np.diff(indices) > distance)+1)
    return [int(g[0] if strength is None else g[np.argmax(strength[g])]) for g in groups]


def peak_correction(dry, mix):
    """Match the full-rate modern output knee. Return only the part it changes."""
    knee = np.maximum(.72, abs(dry))
    excess = np.maximum(0., abs(mix)-knee)
    room = np.maximum(0., .89-knee)
    bent = room*excess/np.maximum(np.hypot(room, excess), 1.e-20)
    return np.sign(mix)*(bent-excess)


def prediction_error(signal, rate, order=6):
    """Regularized local linear prediction on 20 ms frames, with continuous sample history."""
    size = rate//50
    padded = np.pad(signal, (order, -len(signal) % size))
    frames = padded[order:].reshape(-1, size)
    corr = np.stack([np.sum(frames[:, k:]*frames[:, :size-k], axis=1)
                     for k in range(order+1)], axis=1)
    corr[:, 0] = 1.0001*corr[:, 0]+1.e-12
    j = np.arange(order)
    coef = np.linalg.solve(corr[:, abs(j[:, None]-j)], corr[:, 1:, None])[..., 0]
    err = frames.copy()
    for k in range(order):
        history = padded[order-k-1:len(padded)-k-1].reshape(frames.shape)
        err -= coef[:, k, None]*history
    return abs(err.ravel()[:len(signal)])


def outliers(a, rate, minimum, ratio):
    # The event must not inflate its own background estimate. Compare both
    # sides, excluding 0.5 ms, and ignore unavailable context near the ends.
    width = 2*round(.0015*rate)+1
    offset = width//2+round(.0005*rate)
    floor = np.sqrt(np.maximum(0, uniform_filter1d(a*a, size=width)))
    left = np.r_[np.zeros(offset), floor[:-offset]]
    right = np.r_[floor[offset:], np.zeros(offset)]
    return a > np.maximum(minimum, ratio*np.maximum(left, right))


def click_tracks(delta, rate, strong=False):
    """Use a separate high band above the internal wet bandwidth as corroboration."""
    # The limiter audit reproduces the original 47-tap screen.
    half = 23 if strong else 63
    hp = firwin(2*half+1, max(15000, .31*rate), fs=rate, pass_zero=False,
                window=("kaiser", 9 if strong else 12))
    filtered = lfilter(hp, [1.], np.pad(delta, (0, half)))[half:]
    hf = abs(filtered)
    if strong:
        return outliers(hf, rate, .00032, 12), hf
    high = outliers(hf, rate, .000012, 2)
    weak = outliers(hf, rate, .000008, 2)
    lpc = outliers(prediction_error(delta, rate), rate, .00012, 5)
    candidates = high | (weak & maximum_filter1d(lpc, size=17))
    # Near the noise floor, the interpolation filter can leave a pitched
    # image. Check for an isolated impulse, edge or short rounded pulse
    # before raising a click alert. Loud transients always get reviewed.
    indices = np.flatnonzero(candidates & (hf < .00032))
    if len(indices):
        windows = np.lib.stride_tricks.sliding_window_view(np.pad(filtered, 24), 49)
        shapes = []
        for pulse in [np.ones(1), np.ones(150), *(np.hanning(n) for n in (6, 9, 12, 16, 20))]:
            response = np.convolve(hp, pulse)
            for i in np.flatnonzero(abs(response) >= .9*max(abs(response))):
                shape = response[i-24:i+25]
                shapes.append(shape/np.linalg.norm(shape))
        bank = np.stack(shapes).T
        for start in range(0, len(indices), 4096):
            batch = indices[start:start+4096]
            local = windows[batch]
            peak = np.max(abs(local@bank), axis=1)
            candidates[batch] = peak > .85*np.linalg.norm(local, axis=1)
    return candidates, hf


def discontinuities(dry, wet, rate, correction=None):
    """Separate modeled limiter transients from unexpected discontinuities."""
    delta = wet.astype(float)-dry
    clicks, strength = click_tracks(delta if correction is None else delta-correction, rate)
    gap = max(1, round(.002*rate))
    if correction is None:
        # With no pre-knee trace a peak transient needs a listening check.
        near_peak = maximum_filter1d(abs(wet) >= .72, size=127)
        found = {"peak-review": cluster(np.flatnonzero(clicks & near_peak), gap, strength)}
        clicks &= ~near_peak
    else:
        found = {}
    # Padding the FIR beyond EOF can itself make a step. Keep boundary
    # events visible without treating them as interior discontinuities.
    edge = np.r_[np.flatnonzero(clicks[:63]), len(clicks)-63+np.flatnonzero(clicks[-63:])]
    found["boundary"] = cluster(edge, gap)
    clicks[:63] = clicks[-63:] = False
    found["click"] = cluster(np.flatnonzero(clicks), gap, strength)
    if correction is not None and np.any(correction):
        # Keep the original strong-transient threshold for the separate
        # limiter audit. Subtracting the modeled correction above never
        # erases an unrelated additive click at the same sample.
        raw, amplitude = click_tracks(delta, rate, strong=True)
        related = raw & ~maximum_filter1d(clicks, size=9) & maximum_filter1d(abs(correction) > 1.e-6, size=49)
        found["knee"] = cluster(np.flatnonzero(related), gap, amplitude)
    return found


def defects(dry, wet, rate, correction=None):
    """Detect new flat peaks, missing signal and sounds in digital pauses."""
    if (rate not in (44100, 48000, 96000) or dry.shape != wet.shape or dry.ndim != 1
            or len(dry) < rate//10 or not np.isfinite(dry).all() or not np.isfinite(wet).all()):
        raise ValueError("Expected finite aligned mono audio at 44.1, 48 or 96 kHz")
    found = discontinuities(dry, wet, rate, correction)
    found["dropout"] = [int(i) for i, j in spans(abs(wet) <= 1.e-7)
                        if j-i >= round(.00035*rate) and np.max(abs(dry[i:j])) > .001]
    flat = (abs(np.diff(wet)) < 1.e-8) & (abs(wet[:-1]) > .01)
    found["plateau"] = cluster(np.array([i for i, j in spans(flat)
                                         if j-i >= 3 and np.ptp(dry[i:j+1]) > 1.e-5]), rate//100)
    found["pause"], found["tail"] = [], []
    margin = round(.003*rate)
    for i, j in spans(abs(dry) <= 1.e-7):
        if j-i > 2*margin:
            for kind, a, b in [("tail", i, min(i+rate//100, j-margin)),
                               ("pause", i+rate//100, j-margin)]:
                if b <= a:
                    continue
                k = int(a+np.argmax(abs(wet[a:b])))
                if abs(wet[k]) > (1.e-4 if kind == "tail" else 1.e-6):
                    found[kind].append(k)
    found["overload"] = cluster(np.flatnonzero(abs(wet) >= 1), rate//100)
    return found


def peak_location(y):
    """Fourfold interpolated peak estimate, including original sample peaks."""
    i = int(np.argmax(abs(y)))
    up = abs(resample_poly(y, 4, 1, window=("kaiser", 10)))
    j = int(np.argmax(up))
    if up[j] <= abs(y[i]):
        return db(abs(y[i])), i
    return db(up[j]), min(len(y)-1, (j+2)//4)


def compression(x, y):
    """Look for persistent sub-rail peak compression after accounting for constant gain."""
    peak = float(np.max(abs(x)))
    if peak < 1.e-6:
        return None
    z = x/peak
    middle = (abs(z) > .12) & (abs(z) < .35)
    loud = abs(z) > .72
    if min(middle.sum(), loud.sum()) < 32:
        return None
    ratios = y[middle]/x[middle]
    reference = np.median(ratios)
    if reference <= 0:
        return None
    top = y[loud]/x[loud]
    drop = db(np.median(top)/reference)
    return dict(drop=drop, fraction=float(np.mean(top < reference*.8)),
                at=int(np.argmax(abs(x))))


def automation_check(dry, wet, frames, rate):
    """Compare step energy at automation changes with the surrounding residual."""
    delta = np.diff(wet-dry, prepend=0.)
    scores = []
    for frame in frames:
        if frame < rate//100 or frame+rate//100 >= len(delta):
            continue
        n = rate//100
        floor = max(rms(delta[frame-n:frame-4]), rms(delta[frame+5:frame+n]), 1.e-6)
        i = int(frame-3+np.argmax(abs(delta[frame-3:frame+4])))
        if abs(delta[i]) > .001:
            scores.append((db(abs(delta[i])/floor), i))
    return dict(max_db=max((v for v, _ in scores), default=None),
                points=cluster(np.array([i for v, i in scores if v > 24]), rate//500))


def knee_test(dry, wet, before, rate):
    """Isolate the nonlinear correction and compare with 4x and 8x reference processing."""
    change = peak_correction(dry, before)
    if np.max(abs(before+change-wet)) > 1.e-6:
        raise ValueError("Output does not match the probe and modeled limiter")
    affected = np.flatnonzero(abs(change) > 1.e-6)
    result = dict(knee_samples=len(affected), max_reduction=float(np.max(abs(change))),
                  knee_db=db(rms(change)/max(rms(dry), 1.e-12)))
    # Oversample only windows near the largest reductions. Retain guard
    # samples and compare only the nonlinear correction in the common band.
    centre = int(np.argmax(abs(change)))
    start = min(max(centre-rate//4, 0), max(0, len(wet)-rate//2))
    stop = min(start+rate//2, len(wet))
    def correction(factor):
        z = np.stack([dry[start:stop], before[start:stop]])
        up = resample_poly(z, factor, 1, axis=1, window=("kaiser", 12))
        return resample_poly(peak_correction(*up), 1, factor, window=("kaiser", 12))
    def energy(x):
        power = np.fft.rfft(x*np.hanning(len(x)))
        hz = np.fft.rfftfreq(len(x), 1/rate)
        return np.linalg.norm(power[(hz > 80) & (hz < 16000)])
    ref = correction(8)
    base = max(energy(dry[start:stop]), 1.e-12)
    result.update(knee_at=centre, fold_db=db(energy(change[start:stop]-ref)/base),
                  fold4_db=db(energy(correction(4)-ref)/base))
    return result, change
