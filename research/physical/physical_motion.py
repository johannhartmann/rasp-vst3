"""Offline Rasp experiments: source obstruction, flexible entrainment and tract motion.

Input and output are mono float at 48 kHz. Everything inside the audio path is
derived from the input. Seeded random numbers and phase states control filters
and aperture only. No added oscillator audio or noise generator.
"""

from dataclasses import dataclass
import math
import numpy as np
from scipy import linalg, ndimage as ndi, signal
import parselmouth

FS = 24000
H = 120  # LPC every 5 ms
N = 6 * H  # 30 ms window
P = 20
TAU = 2 * np.pi
WIN = signal.windows.hann(N, sym=False) / 3


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def low(z, f, order=2):
    return signal.sosfiltfilt(signal.butter(order, f, fs=FS, output="sos"), z, axis=-1)


def rms(z, f=32):
    return np.sqrt(np.maximum(0.0, low(z * z, f)) + 1e-18)


@dataclass(frozen=True)
class Parameters:
    seed: int = 1701
    intensity: float = 1.0
    free_hz: float = 69.0
    lock_hz: float = 5.2
    tract: float = 1.0
    rasp: float = 1.0
    growl: float = 1.0
    # (seconds, expression, rasp depth, growl depth). Interpolate gains separately.
    automation: tuple = ()


def controls(t, p):
    if not p.automation:
        return (
            np.ones_like(t, dtype=float),
            np.full_like(t, p.rasp, dtype=float),
            np.full_like(t, p.growl, dtype=float),
        )
    points = np.asarray(p.automation, dtype=float)
    if (
        points.ndim != 2
        or points.shape[1] != 4
        or not np.isfinite(points).all()
        or points[0, 0] < 0
        or np.any(np.diff(points[:, 0]) <= 0)
        or np.any(points[:, 1:] < 0)
        or np.any(points[:, 1:] > 1)
    ):
        raise ValueError(
            "Expected increasing time, expression, rasp, growl with gains in [0,1]"
        )
    lanes = [np.interp(t / FS, points[:, 0], v) for v in points[:, 1:].T]
    return lanes[0], lanes[1] * p.rasp, lanes[2] * p.growl


def redistribute(x, f, drive, grain):
    """Redistribute upper harmonic energy, preserving phase and the lowest partials."""
    # Compare against the same source aperture with no spectral redistribution.
    # An alternating smooth profile follows the harmonics around F2 and F3.
    window = np.sqrt(WIN)
    pad = np.pad(x, (N // 2, N))
    out = np.zeros_like(pad)
    freqs = np.fft.rfftfreq(N, 1 / FS)
    texture = grain - low(grain, 15)
    for k in range(0, len(x) + N // 2, H):
        j = min(k, len(x) - 1)
        if drive[j] < 1e-5:
            continue
        band = smooth((freqs - max(660, f[j] * 2.1)) / 550) * smooth(
            (5600 - freqs) / 1250
        )
        tilt = np.cos(np.pi * (freqs / f[j] - 0.18)) * 0.62 + 0.38 * np.sin(
            freqs * TAU / 1700
        )
        z = np.fft.rfft(pad[k : k + N] * window)
        energy = abs(z) ** 2 * band
        gain = 10 ** (tilt * drive[j] * np.tanh(texture[j] * 4.8) * (8 / 20))
        norm = np.sqrt((energy.sum() + 1e-12) / (np.sum(energy * gain**2) + 1e-12))
        out[k : k + N] += window * np.fft.irfft(z * band * (gain * norm - 1), n=N)
    return out[N // 2 : N // 2 + len(x)]


def source_model(x, f):
    """Autocorrelation LPC, pitch-smoothed to avoid fitting each partial."""
    pre = signal.lfilter([1, -0.86], [1], x)
    u = np.pad(pre, (N // 2 + P, N))
    residual = np.zeros_like(u)
    filters = []
    for pos in range(0, len(x) + N // 2, H):
        frame = u[pos : pos + N + P]
        w = frame[P:] * WIN
        ac = np.correlate(w, w, "full")[N - 1 : N + P]
        blur = max(32.0, f[max(0, min(pos, len(x) - 1))] * 0.27)
        ac *= np.exp(-0.5 * (TAU * blur / FS * np.arange(P + 1)) ** 2)
        ac[0] = ac[0] * 1.009 + 1e-15
        a = np.r_[1.0, linalg.solve_toeplitz(ac[:-1], -ac[1:])]
        filters.append(a)
        residual[pos : pos + N] += WIN * signal.lfilter(a, [1], frame)[P:]
    return pre, residual[N // 2 : N // 2 + len(x)], filters


def epochs(e, f):
    """Track approximate closures by nudging an integrated pitch clock to residual peaks."""
    grid = np.arange(len(f))
    cycles = np.cumsum(f / FS)
    power = np.abs(e - low(e, 730)) + 0.4 * np.abs(e)
    target = 0.55
    marks = []
    while target < cycles[-1]:
        k = np.searchsorted(cycles, target)
        span = max(3, int(0.31 * FS / f[k]))
        l = max(0, k - span)
        h = min(len(e), k + span + 1)
        w = power[l:h] * (
            0.28 + 0.72 * np.cos((grid[l:h] - k) * np.pi / (2 * span)) ** 2
        )
        peak = l + w.argmax()
        pos = int(round(0.35 * k + 0.65 * peak))
        marks.append(pos)
        target = cycles[pos] + 1.0
    marks = np.asarray(marks, dtype=int)
    # Continuous carrier phase through the regions with no audio as well.
    theta = np.interp(grid, marks, np.arange(len(marks), dtype=float))
    return marks, theta


def coupled_phase(f, theta, effort, stability, drift, p, rattle=False):
    """Phase in cycles. One state pulled to an integer ratio, never hard reset."""
    hop = 12
    hz = np.clip(
        (p.free_hz + (9 if rattle else 0))
        + (effort - 0.5) * 12
        + (13 if rattle else 8) * drift,
        46,
        108,
    )
    base = low(hz, 4)
    guide = low(f, 7)
    control = np.arange(0, len(f), hop)
    phi = np.empty(len(control))
    ratio = np.empty(len(control))
    speed = np.empty(len(control))
    pref = guide[control] / base[control]
    n = int(np.clip(round(pref[0]), 2, 9))
    next_n = n
    pending = 0
    phase = 0.16
    for j, k in enumerate(control):
        best = min(9, max(2, round(pref[j])))
        if best != n and abs(pref[j] - n) > 0.63:
            if best != next_n:
                next_n = best
                pending = 0
            pending += 1
            if pending >= 65:  # require a persistent candidate for 32.5 ms
                n = best
                pending = 0
        else:
            pending = 0
        # A low phase error on a steady vowel can persist. On a glide the
        # distance from resonance increases and pull weakens.
        pull = p.lock_hz * (0.47 if rattle else 1.0) * stability[k] * effort[k] ** 0.5
        pull *= math.exp(-0.5 * ((f[k] / n - base[k]) / 10.0) ** 2)
        vel = hz[k] + pull * math.sin(TAU * (theta[k] - n * phase - 0.07))
        phi[j] = phase
        speed[j] = vel
        ratio[j] = n
        phase += vel * hop / FS
    # Include the next control knot so the last fraction of a hop advances.
    full = np.interp(
        np.arange(len(f)), np.r_[control, control[-1] + hop], np.r_[phi, phase]
    )
    return full, (ratio, speed, hz[control])


def reshape(a, f0, strength, mode):
    """Shift and re-damp resonances of this particular frame by pole manipulation."""
    if strength < 0.001:
        return a
    z = np.roots(a)
    ang = np.angle(z)
    freq = np.abs(ang) * FS / TAU
    radii = np.maximum(abs(z), 1e-8)
    width = -np.log(radii) * FS / np.pi
    confidence = (
        smooth((freq - 200) / 270)
        * smooth((5100 - freq) / 1100)
        * smooth((1400 - width) / 940)
    )
    # Sparse harmonics are weak evidence of a true resonance.
    w = confidence * strength * (1 - 0.45 * smooth((f0 - 315) / 230))
    mid = np.exp(-0.5 * ((freq - 1350) / 735) ** 2)
    top = np.exp(-0.5 * ((freq - 2950) / 770) ** 2)
    if mode == "rattle":
        shift = 0.038 * mid + 0.023 * top
        narrow = 0.12 * mid + 0.26 * top
    elif mode == "distortion":
        shift = 0.015 * mid + 0.028 * top
        narrow = 0.06 * mid + 0.22 * top
    elif mode == "rasp":
        shift = 0.009 * mid + 0.015 * top
        narrow = 0.04 * mid + 0.19 * top
    else:
        shift = -0.043 * mid + np.clip((3000 - freq) * 0.000062, -0.037, 0.037) * top
        narrow = 0.10 * mid + 0.26 * top
    # Keep conjugate pairs and preserve all poles inside the unit circle.
    r = np.minimum(
        0.997, radii * np.exp(w * narrow * np.minimum(width, 500) * np.pi / FS)
    )
    return np.poly(r * np.exp(1j * ang * (1 + w * shift))).real


def synthesis(x, pre, filters, excitation, stress, f):
    """Warm each frame, reconstruct all layers and compare to an identity path."""
    names = [
        "aperture",
        "locked",
        "tract",
        "new_rasp",
        "new_growl",
        "new_rattle",
        "free_run",
        "attenuate",
        "gated",
        "new_creak",
        "new_distortion",
    ]
    # Share the exact same coupled excitation between locked and tract.
    order = [0, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    modes = [
        None,
        None,
        "auto",
        "rasp",
        "growl",
        "rattle",
        None,
        None,
        "auto",
        None,
        "distortion",
    ]
    pad = 2 * N
    inp = np.pad(pre, (pad + N // 2 + P, N))
    diff = np.pad(excitation - 1.0, ((0, 0), (pad + N // 2, N)))
    out = np.zeros((len(names), len(x) + 2 * N))
    changes = []
    for pos, a in zip(range(0, len(x) + N // 2, H), filters):
        sl = slice(pos, pos + pad + N)
        index = min(pos, len(x) - 1)
        if (
            np.max(abs(diff[:, pad + pos : pad + pos + N])) < 1e-9
            and stress[:, index].max() < 1e-5
        ):
            continue
        frame = inp[pos : pos + pad + N + P]
        r = signal.lfilter(a, [1.0], frame)[P:]
        original = frame[P + pad :]
        # Flow surrogate from a leaky integral of the LPC residual. Changing
        # aperture also changes its derivative, even at constant pressure.
        # d(AU)/dt = A dU/dt + U dA/dt. Extra edge term is normalized
        # by a low-frequency leak and vanishes at constant transmission.
        flow = signal.lfilter([1.0], [1.0, -0.956], r)
        gain = diff[:, sl]
        dg = np.diff(gain, axis=1, prepend=gain[:, :1])
        signal_in = r * (1 + gain) + 0.63 * flow * dg
        # Pure attenuation control omits closing-flank shaping and derivative.
        signal_in[6] = r * (1 + gain[6])
        for j, (mode, idx) in enumerate(zip(modes, order)):
            b = reshape(a, f[index], stress[idx, index], mode) if mode else a
            wet = signal.lfilter([1.0], b, signal_in[idx])[pad:]
            out[j, pos : pos + N] += WIN * (wet - original)
            if j == 2:
                changes.append(np.linalg.norm(b - a))
    out = signal.lfilter([1.0], [1.0, -0.86], out[:, N // 2 : N // 2 + len(x)], axis=-1)
    return dict(zip(names, out)), float(np.max(changes, initial=0.0))


def render(samples, p=Parameters()):
    """Return unnormalized renders plus 2 kHz control traces and diagnostics."""
    raw = np.asarray(samples, dtype=np.float64)
    if raw.ndim != 1 or len(raw) < 24000 or not np.isfinite(raw).all():
        raise ValueError("Expected finite mono 48 kHz input of 0.5 s or longer")
    if not (
        0 <= p.intensity <= 1
        and 0 <= p.rasp <= 1
        and 0 <= p.growl <= 1
        and 0 <= p.tract <= 1
        and 0 <= p.lock_hz <= 12
        and 40 <= p.free_hz <= 105
    ):
        raise ValueError("Invalid parameter range")
    x = signal.resample_poly(raw, 1, 2)
    t = np.arange(len(x))
    expression, rasp, growl = controls(t, p)
    rng = np.random.default_rng(p.seed)

    def motion(hz):
        step = FS / hz
        knots = np.arange(0, len(x) + step, step)
        return np.interp(t, knots, rng.uniform(-1, 1, len(knots)))

    pitch = parselmouth.Sound(x, FS).to_pitch_ac(0.005, 68, pitch_ceiling=820)
    est = pitch.selected_array
    good = est["frequency"] > 0
    f = (
        np.interp(t / FS, pitch.xs()[good], est["frequency"][good])
        if good.any()
        else np.full(len(x), 160.0)
    )
    q = np.interp(t / FS, pitch.xs(), est["strength"] * good)
    level = rms(x, 23)
    ref = max(1e-6, np.percentile(level, 92))
    breath = rms(x - low(x, 5200, 4), 38) / (rms(x, 38) + 0.025 * ref)
    confidence = (
        smooth((q - 0.38) / 0.43)
        * smooth((level / ref - 0.016) / 0.105)
        * (1 - smooth((breath - 0.28) / 0.44))
    )
    # A gentle vowel ramp. Confidence is stricter than the musical envelope.
    voice = np.clip(low(confidence, 17), 0, 1)
    gate = confidence * voice * smooth(np.minimum(t, t[::-1]) / (FS * 0.014))
    bright = np.clip(rms(x - low(x, 1100), 10) / (level + 0.08 * ref), 0, 1)
    energy = smooth((rms(x, 8) / ref - 0.08) / 0.91)
    speed = abs(np.gradient(low(np.log2(f), 12))) * FS
    stable = np.exp(-speed / 3.0)
    # Long vowels can build up more pressure than snippets.
    persistence = np.clip(low(voice, 3.8), 0, 1)
    drive = np.clip(0.24 + 0.45 * energy + 0.23 * persistence + 0.16 * bright, 0, 1)
    effort = gate * drive
    pre, e, filters = source_model(x, f)
    marks, theta = epochs(e, f)
    phi, (ratio, hz, free) = coupled_phase(
        f, theta, effort, stable, motion(15.0) + 0.41 * motion(46.0), p
    )
    rphi, (rn, rhz, _) = coupled_phase(
        f, theta, effort, stable, motion(22.0) + 0.66 * motion(72.0), p, True
    )

    # Per-cycle obstruction. No random delays. The shape at the instant
    # of closure and the amount that gets through depend on one aperture.
    pos = theta - np.floor(theta + 0.5)

    def per_pulse(values):
        i = np.rint(theta).astype(int)
        # Crossfade on the open flanks, away from the residual maximum.
        a = smooth((abs(pos) - 0.21) / 0.29) * 0.5
        return (
            values[i] * (1 - a)
            + values[np.clip(i + np.sign(pos).astype(int), 0, len(marks) - 1)] * a
        )

    pulse = rng.uniform(size=len(marks))
    burst = smooth(0.52 + 0.70 * motion(38) + 0.21 * motion(8))
    # Weak and strong closures, with temporal clustering and effort dependence.
    local_depth = 0.14 + 0.86 * smooth((pulse - 0.29) / 0.48)
    irr = per_pulse(local_depth) * (0.37 + 0.63 * burst)
    aperture = np.exp(-0.5 * (pos / (0.11 + 0.18 * irr)) ** 2)
    fine = irr * (0.43 + 0.57 * aperture)
    # The oscillators determine occlusion, never a new sound source.
    spread = 0.65 + 0.35 * motion(12)
    close = ((1 + np.cos(TAU * phi)) * 0.5) ** (1.15 + 1.50 * spread)
    roll = close * (0.41 + 0.59 * spread)
    # Control case, same unconstrained frequency but pull strength = 0.
    phi_free = np.interp(
        t, np.arange(len(free) + 1) * 12, 0.16 + np.r_[0.0, np.cumsum(free / 2000)]
    )
    roll_free = ((1 + np.cos(TAU * phi_free)) * 0.5) ** (1.15 + 1.50 * spread) * (
        0.41 + 0.59 * spread
    )
    # Rattle has sharper, intermittent contacts, followed by short releases.
    gap = 0.51 + 0.22 * motion(8.5) + 0.12 * motion(33)
    contact = smooth((np.cos(TAU * rphi) - gap) / 0.39)
    decay = signal.lfilter([0.062], [1.0, -0.938], contact)
    strike = np.clip(0.91 * contact + 0.24 * decay, 0, 1)
    groups = low(motion(10), 7)
    grouped = (0.23 + 0.77 * smooth(0.47 + 1.15 * groups)) * (
        0.65 + 0.35 * smooth(persistence)
    )

    # A finite opening is maintained at every sample. Pulse flanks become
    # steeper on release. Compensation is slow relative to individual closures.
    def transmit(obstruction, press):
        opening = 1 - np.clip(obstruction, 0, 0.94)
        mean = np.maximum(0.48, low(opening, 11))
        transmission = opening / mean
        narrow = np.exp(-0.5 * ((pos + 0.025) / (0.040 + 0.066 * (1 - press))) ** 2)
        return transmission * (1 + press * (narrow - 0.16) * 0.94)

    # Stronger accents can appear after a vowel is established. The
    # obstruction never has to continue for the whole sustain.
    age = t - np.maximum.accumulate(np.where(voice < 0.46, t, 0))
    late = smooth((age / FS - 0.042) / 0.140)
    accent = 0.55 + 0.45 * smooth(0.46 + motion(5.5) * 0.51 + 0.36 * motion(2.7))
    release = np.minimum.accumulate(np.where(voice < 0.46, t, len(t))[::-1])[::-1] - t
    # Let the gesture die out during still-voiced frames. Short syllables
    # get a shorter release. Time here is measured on the dry track only.
    width = np.clip(0.20 * (release + age) / FS, 0.012, 0.094)
    tail = smooth((release / FS - 0.25 * width) / width)
    gesture = expression * drive * (0.59 + 0.41 * late) * (0.68 + 0.32 * accent) * tail
    strength = p.intensity * gate * gesture
    # A/B a fixed artistic control against the offline gesture. Same pitch,
    # contact sequence, seed, safety gate and tract. Match mean active depth.
    flat = p.intensity * gate * np.sum(gate * gesture) / max(np.sum(gate), 1e-9)
    roll = roll * (0.60 + 0.40 * accent) * (0.88 + 0.26 * late)
    # A rolling onset can resolve into finer grain over a sustained vowel.
    held = smooth((age / FS - 0.24) / 0.42)
    roll_share = 1.03 - 0.57 * held
    grain_share = 0.72 + 0.29 * held

    def contrast(m):
        return smooth((m - 0.18) / 0.56)

    fine = contrast(fine)
    roll = contrast(roll)
    roll_free = contrast(roll_free * (0.60 + 0.40 * accent) * (0.88 + 0.26 * late))
    lift = 0.55 + 0.45 * burst
    shape = (0.19 + 0.78 * lift) * (0.45 + 0.55 * fine)
    squeeze = strength * rasp * shape
    grain = rasp * grain_share * 0.94 * fine
    coarse = strength * grain
    obstruction = grain + growl * roll_share * 0.88 * roll
    mix = transmit(strength * obstruction, squeeze)
    # Pitched creak trial. Occasionally suppress alternate closures while
    # keeping others regular. The pattern weakens through the middle of a note.
    alternate = np.arange(len(marks)) % 2
    sparse = per_pulse(alternate * (0.70 + 0.30 * pulse))
    creak = strength * (
        0.39 + 0.61 * np.maximum(1 - late, 1 - smooth(release / FS / 0.30))
    )
    # Separate ventricular-distortion hypothesis. Clusters of irregular
    # closures, with an intermittent preferred submultiple, plus a sharper rim.
    rough = contrast(0.68 * fine + 0.55 * roll * (0.25 + 0.75 * burst))
    rasp_strength = strength * rasp
    growl_strength = strength * growl
    excitation = np.stack(
        [
            transmit(coarse, squeeze),
            mix,
            transmit(
                rasp_strength * 1.14 * fine, rasp_strength * lift * (0.22 + 0.78 * fine)
            ),
            transmit(
                growl_strength * (1.18 * roll + 0.15 * fine),
                growl_strength * (0.1 + 0.60 * roll + 0.20 * fine),
            ),
            transmit(
                strength * (1.33 * strike * grouped + 0.18 * fine),
                strength * (0.26 + 0.74 * strike),
            ),
            transmit(
                coarse + strength * growl * roll_share * 0.88 * roll_free, squeeze
            ),
            transmit(coarse, 0.0),
            transmit(flat * obstruction, flat * rasp * shape),
            transmit(1.28 * creak * sparse, 0.55 * creak * (1 - sparse)),
            transmit(1.25 * strength * rough, strength * (0.34 + 0.66 * rough)),
        ]
    )

    # Tract controls follow the relevant constriction. The rattle tract
    # follows slower groups of contacts. Rasp has no slow oscillator.
    def tract_envelope(event, level=strength):
        return p.tract * np.clip(low(level * (0.54 + 0.90 * event), 14), 0, 1)

    joint = 0.81 * growl * roll + 0.74 * rasp * fine
    combined = np.maximum(growl, rasp)

    stress = np.stack(
        [
            np.zeros_like(x),
            tract_envelope(joint, strength * combined),
            tract_envelope(fine, rasp_strength),
            tract_envelope(1.48 * roll, growl_strength),
            tract_envelope(2.2 * strike * grouped),
            np.zeros_like(x),
            np.zeros_like(x),
            tract_envelope(joint, flat * combined),
            np.zeros_like(x),
            tract_envelope(rough),
        ]
    )
    layers, change = synthesis(x, pre, filters, excitation, stress, f)
    layers["harmonics"] = layers["aperture"] + redistribute(x, f, rasp_strength, fine)
    # Avoid a lower note when AM reaches the bass. Protect H1 more strongly
    # for low voices while allowing some common AM on very pure high notes.
    results = {}
    crest_ref = rms(x, 10)
    room = crest_ref + 0.016 * np.percentile(crest_ref, 93)
    for name, d in layers.items():
        w = {"new_rasp": 0.90, "new_growl": 0.47, "new_rattle": 0.87}.get(name, 0.76)
        edge = d - low(d, 950)
        d = d - w * low(d, 310) + 1.08 * edge
        if name == "new_rattle":
            # A brief change of slope at contact. Concentrate impact above
            # the lower harmonics so it cannot become a second bass note.
            d = d + 1.25 * edge
            transient = np.gradient(strike) * 14
            impact = (x - low(x, 430)) * (transient + 0.75 * (strike - low(strike, 25)))
            d = d + strength * grouped * 1.35 * (impact - low(impact, 540))
        if name == "new_rasp":
            d = d + 0.54 * edge
        if name == "new_growl":
            d = 1.27 * d - 0.27 * edge
        # Bound local energy and peak excursions without hard clipping.
        budget = 0.78 * (level + 0.028 * ref)
        scale = np.minimum(1.0, budget / (rms(d, 23) + 1e-9))
        pk = ndi.maximum_filter1d(abs(d), size=481)
        scale = np.minimum(scale, 3.0 * (level + 0.035 * ref) / (pk + 1e-9))
        d = d * np.clip(low(scale, 38), 0, 1) * smooth(gate / 0.31)
        # Keep low harmonics anchored in the input voice. Preserve faster
        # texture on the upper partials, where it is heard as a rough edge.
        bass = low(d, 610, 3)
        mids = low(d, 1450) - bass
        kind = {
            "new_rasp": (0.81, 0.92, 0.95),
            "new_growl": (0.48, 0.72, 1.0),
            "new_rattle": (0.45, 0.80, 0.95),
        }.get(name, (0.71, 0.86, 0.95))
        d = kind[0] * bass + kind[1] * mids + kind[2] * (d - mids - bass)
        # Continuous energy budget for the added texture, separate from
        # matching the integrated loudness of the complete audition files.
        depth, cap = {
            "new_growl": (0.65, 0.32),
            "new_rattle": (0.87, 0.355),
            "new_rasp": (0.91, 0.376),
        }.get(name, (0.86, 0.358))
        scale = np.clip(
            low(np.minimum(depth, cap * room / (rms(d, 10) + 1e-10)), 10), 0, 1
        )
        # As a strong sustained obstruction starts competing with a regular
        # input, relax it. Compare the change across one input cycle, so
        # shifts of vowel colour alone don't consume the modulation budget.
        # The test is homogeneous under input scaling and only uses dry F0.
        texture = d * scale
        lag = t - FS / f
        added_error = rms(texture - np.interp(lag, t, texture), 14)
        note_limit = {"new_growl": 0.355, "new_rattle": 0.395, "new_rasp": 0.46}.get(
            name, 0.392
        )
        # Half-frequency movement can dominate a low note in particular.
        if name != "new_rasp":
            note_limit = note_limit * (0.78 + 0.22 * smooth((f - 145.0) / 110.0))
        protect = np.minimum(1.0, note_limit * room / (added_error + 1e-10))
        d = texture * np.clip(low(protect, 22), 0.0, 1.0)
        # Zero the tail outside a user-defined lane even when filters ring.
        activity = gate if name == "gated" else gate * expression
        if name in ("aperture", "attenuate", "harmonics", "new_rasp"):
            activity = activity * rasp
        if name == "new_growl":
            activity = activity * growl
        if name in ("tract", "locked", "free_run", "gated"):
            activity = activity * combined
        mask = np.interp(np.arange(len(raw)) * 0.5, t, smooth(activity / 0.15))
        wet = signal.resample_poly(d, 2, 1)[: len(raw)]
        results[name] = raw + wet * mask if p.intensity > 0 else raw.copy()
        if not np.isfinite(results[name]).all():
            raise RuntimeError("invalid audio")
    trace = {
        "time": t[::12] / FS,
        "pitch": f[::12],
        "gate": gate[::12],
        "strength": strength[::12],
        "gesture": gesture[::12],
        "flat": flat[::12],
        "expression": expression[::12],
        "rasp_depth": rasp[::12],
        "growl_depth": growl[::12],
        "theta": theta[::12],
        "phi": phi[::12],
        "ratio": ratio,
        "rate": hz,
        "free": free,
        "rattle_rate": rhz,
        "rattle_ratio": rn,
        "rattle_phase": rphi[::12],
        "fine": fine[::12],
        "roll": roll[::12],
        "contact": strike[::12],
        "tract": stress[1, ::12],
    }
    return (
        results,
        trace,
        {
            "min_transmission": float(excitation.min()),
            "max_filter_delta": change,
            "closure_count": len(marks),
        },
    )
