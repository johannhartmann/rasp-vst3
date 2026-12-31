"""Offline pitched creaking and grouped arytenoid-style rattle experiments.

Mono 48 kHz -> two mono 48 kHz arrays. Pitch, event positions and envelopes
are internal estimates. The only audio excitation is the dry vocal.
"""

from dataclasses import dataclass
import numpy as np
from scipy import signal, ndimage as ndi
import parselmouth
from physical_motion import FS, TAU, N, H, WIN, smooth, low, rms, source_model, epochs


@dataclass(frozen=True)
class ContactSettings:
    rattle: float = 1.0
    creak: float = 1.0
    seed: int = 55031
    # (seconds, rattle, creaking), piecewise linear controls
    automation: tuple = ()


def controls(settings, t):
    gains = np.asarray([settings.rattle, settings.creak], dtype=float)
    if not np.all((gains >= 0) & (gains <= 1)):
        raise ValueError("Both intensities must be within [0,1]")
    lanes = np.ones((2, len(t)))
    if len(settings.automation):
        m = np.asarray(settings.automation, dtype=float)
        if (
            m.ndim != 2
            or m.shape[1] != 3
            or not np.all(np.isfinite(m))
            or m[0, 0] < 0
            or np.any(np.diff(m[:, 0]) <= 0)
            or np.any((m[:, 1:] < 0) | (m[:, 1:] > 1))
        ):
            raise ValueError(
                "Expected increasing time, rattle and creaking, both gains within [0,1]"
            )
        lanes = np.array([np.interp(t / 48000, m[:, 0], col) for col in m[:, 1:].T])
    return gains[:, None] * lanes


def activity(x):
    """Dry-only estimates. Fill pitch gaps to keep clocks moving but gate their sound."""
    t = np.arange(len(x))
    pit = parselmouth.Sound(x, FS).to_pitch_ac(0.005, 68, pitch_ceiling=820)
    est = pit.selected_array
    good = est["frequency"] > 0
    f = (
        np.interp(t / FS, pit.xs()[good], est["frequency"][good])
        if good.any()
        else np.full(len(t), 160.0)
    )
    q = np.interp(t / FS, pit.xs(), est["strength"] * good)
    level = rms(x, 23)
    ref = max(1e-6, np.percentile(level, 94))
    breath = rms(x - low(x, 5150, 4), 38) / (rms(x, 38) + 0.017 * ref)
    confidence = (
        smooth((q - 0.38) / 0.43)
        * smooth((level / ref - 0.016) / 0.105)
        * (1 - smooth((breath - 0.28) / 0.44))
    )
    voice = np.clip(low(confidence, 17), 0, 1)
    gate = confidence * voice * smooth(np.minimum(t, t[::-1]) / (FS * 0.014))
    border = voice < 0.49
    age = t - np.maximum.accumulate(np.where(border, t, 0))
    left = np.minimum.accumulate(np.where(border, t, len(t))[::-1])[::-1] - t
    force = smooth((rms(x, 9) / ref - 0.09) / 0.79)
    return f, gate, age / FS, left / FS, level, ref, force


def noise_control(rng, n, rate):
    """Slow bounded random control, never added to audio."""
    knots = np.arange(0, n + FS / rate, FS / rate)
    return np.interp(np.arange(n), knots, rng.uniform(-1, 1, len(knots)))


def uneven_pulses(theta, marks, f, age, left, force, rng):
    # Every block closes on the original phase. Irregular two- to five-pulse
    # motifs and single recovery pulses break up sustained 1:2 motion.
    count = len(marks)
    level = np.zeros(count)
    shift = np.zeros(count)
    block = np.zeros(count)
    i = 0
    while i < count:
        kind = rng.choice(5, p=[0.26, 0.23, 0.17, 0.13, 0.21])
        pattern = (
            [0.9, -1.0],
            [1.0, -0.92, -0.21],
            [0.96, -0.3, -1.0, 0.34],
            [0.15],
            [0.80, -1.0, 0.62, -0.69, 0.06],
        )[kind]
        k = min(len(pattern), count - i)
        power = rng.uniform(0.65, 1.10)
        level[i : i + k] = np.array(pattern[:k]) * power * rng.uniform(0.78, 1.12, k)
        if k > 1:
            # First marks stay put, the next pulse is late, its successor
            # pays back the delay. Cap compensation on lower notes.
            shift[i + 1] = min(0.00040, 0.055 / f[marks[i + 1]]) * FS * power
            if k > 2:
                shift[i + 2] = -0.29 * shift[i + 1]
        block[i : i + k] = i
        i += k
    n = len(theta)
    pos = theta - np.floor(theta + 0.5)
    ip = np.rint(theta).astype(int)
    # Interpolate gain on the flanks, away from the dry closure.
    blend = 0.5 * smooth((abs(pos) - 0.24) / 0.26)
    neighbour = np.clip(ip + np.sign(pos).astype(int), 0, count - 1)
    asym = level[ip] * (1 - blend) + level[neighbour] * blend
    # Grouping is prominent at re-attacks and where level is falling.
    swell = smooth(
        0.52 + 0.70 * noise_control(rng, n, 9.3) + 0.2 * noise_control(rng, n, 27)
    )
    boundary = np.maximum(
        np.exp(-(((age - 0.076) / 0.115) ** 2)), np.exp(-(((left - 0.09) / 0.128) ** 2))
    )
    accent = 0.22 + 0.65 * boundary + 0.67 * swell
    amount = np.clip(accent * (1.07 - 0.18 * force), 0, 1.1)
    # Peak width and interval change together, without discontinuous shifts.
    window = smooth((0.48 - abs(pos)) / 0.29)
    delta = window * (shift[ip] - 0.19 * asym * pos * FS / f)
    return (
        asym,
        amount,
        delta,
        window,
        dict(pulse_gain=level, shift=shift, group=block.astype(int)),
    )


def rattle_contacts(f, theta, age, force, rng):
    """Two weakly related movement rates pass a drifting contact threshold.

    Crossing velocity controls impact. More penetration implies a longer closure
    and a larger release. A shallow excursion can miss entirely.
    """
    n = len(f)

    def drift(r):
        return noise_control(rng, n, r)

    build = smooth((age - 0.016) / 0.19)
    accent_hz = np.clip(9.4 - 3.1 * build + 1.65 * drift(6) + 1.2 * drift(14), 4, 12)
    phase = TAU * np.cumsum(accent_hz) / FS
    group = smooth(
        (np.sin(phase + 0.44 * np.sin(phase + 0.9)) + 0.36 * drift(11) + 1.02) / 1.83
    )
    # Two distinct detuned motions with a small pull from glottal closures.
    rate = np.clip(
        47 + 0.040 * f + 6 * force + 9 * drift(13) + 8 * drift(52) + 5 * drift(135),
        38,
        97,
    )
    guide = low(f / rate, 5)
    ratio = np.clip(np.rint(guide), 2, 9)
    base = np.cumsum(rate) / FS
    # The weak glottal pull fades completely before a ratio transition.
    link = smooth((guide - 2.55) / 0.54) * smooth((0.47 - abs(guide - ratio)) / 0.24)
    primary = base + 0.018 * np.sin(TAU * (theta / ratio - base)) * link
    other = (
        np.cumsum(np.clip(1.34 * rate + 11 * drift(19) + 7 * drift(71), 54, 127)) / FS
    )
    position = (
        0.78 * np.cos(TAU * primary)
        + 0.41 * np.cos(TAU * other + 0.43)
        + 0.13 * np.cos(2 * TAU * primary - 1.1)
    )
    gap = 0.70 - 0.56 * group - 0.10 * force + 0.13 * drift(25) + 0.062 * drift(136)
    depth = np.clip((position - gap) / 1.14, 0, 1)
    contact = smooth(depth**0.72)
    direction = np.gradient(contact) * FS / 1200
    # Separate collision and rebound. Damping over a few milliseconds.
    hit = np.maximum(direction, 0.0)
    lift = np.maximum(-direction, 0.0)
    return contact, hit, lift, group, rate, other


def vocal_filter(delta, filters):
    """Time-varying synthesis with 30 ms Hann overlap-add and warmed-up IIR states."""
    pad = 2 * N
    inp = np.pad(delta, ((0, 0), (pad + N // 2, N)))
    out = np.zeros((len(delta), delta.shape[-1] + 2 * N))
    for pos, a in zip(range(0, delta.shape[-1] + N // 2, H), filters):
        shot = signal.lfilter([1.0], a, inp[:, pos : pos + pad + N], axis=-1)[:, pad:]
        out[:, pos : pos + N] += WIN * shot
    return signal.lfilter(
        [1.0], [1.0, -0.86], out[:, N // 2 : N // 2 + delta.shape[1]], axis=-1
    )


def protect(diff, x, level, ref, kind):
    # Preserve the input's low partials while allowing audible constriction
    # near the upper vowel resonances. Bound the added signal only.
    diff = low(diff, 4170, 3)
    body = low(diff, 650, 3)
    middle = low(diff, 1450, 3) - body
    top = diff - middle - body
    if kind == "rattle":
        change = 0.16 * body + 0.91 * middle + 1.81 * top
        amount = 0.286
    else:
        change = 0.14 * body + 0.86 * middle + 1.38 * top
        amount = 0.283
    room = level + 0.012 * ref
    env = rms(change, 13)
    # Avoid boosting the noise floor on a near-sinusoidal or breathy vowel.
    match = amount * room / (env + 0.048 * room)
    scale = np.clip(low(np.minimum(2.15, match), 19), 0, 2.15)
    change = change * scale
    bound = ndi.maximum_filter1d(abs(change), size=601)
    g = np.clip(low(np.minimum(1, 2.30 * room / (bound + 1e-12)), 41), 0, 1)
    change *= g
    # Match the available vowel support to avoid treble spray on pure tones.
    band = low(change, 1550, 3)
    present = rms(x - low(x, 1400, 3), 13)
    allow = 0.74 * present + 0.052 * room
    hi = change - band
    return band + hi * np.clip(
        low(np.minimum(1, allow / (rms(hi, 13) + 1e-12)), 21), 0, 1
    )


def guard(d, f, level, ref, threshold):
    # A perfectly alternating perturbation repeats better after two cycles than
    # after one. Measure that advantage in the added signal alone, testing
    # periods 2 to 4. Relax any unusually coherent run, retaining the non-
    # repeating transients. Using symmetric lags keeps the change centred.
    theta = np.cumsum(f) / FS

    def error(n):
        later = np.interp(theta + 0.5 * n, theta, d)
        sooner = np.interp(theta - 0.5 * n, theta, d)
        return low((later - sooner) ** 2, 18)

    difference = error(1) - np.minimum.reduce([error(n) for n in (2, 3, 4)])
    risk = np.sqrt(np.maximum(0, difference))
    ratio = threshold * (level + 0.015 * ref) / (risk + 1e-10)
    limit = np.clip(low(np.minimum(ratio, 1), 30), 0, 1)
    return d * limit, limit


def render_contacts(samples, settings=ContactSettings()):
    """Return unnormalized 48 kHz audio and control diagnostics."""
    raw = np.asarray(samples, dtype=float)
    if raw.ndim != 1 or len(raw) < 24000 or not np.isfinite(raw).all():
        raise ValueError("Expected finite 48 kHz mono of at least 0.5 s")
    lanes = controls(settings, np.arange(len(raw)))
    x = signal.resample_poly(raw, 1, 2)
    t = np.arange(len(x))
    f, gate, age, left, level, ref, force = activity(x)
    _, e, filters = source_model(x, f)
    marks, theta = epochs(e, f)
    seed1, seed2 = np.random.SeedSequence(settings.seed).spawn(2)
    k, weight, delay, peak, pulses = uneven_pulses(
        theta, marks, f, age, left, force, np.random.default_rng(seed1)
    )
    # Alter pulse width, neighbouring spacing and strength on the same event.
    # An attenuated second lobe follows the narrow, high-contact pulses.
    moved = np.interp(t - delay, t, e)
    follow = np.interp(t - np.minimum(0.00082, 0.135 / f) * FS, t, moved)
    cdelta = (
        moved * (1 + 0.69 * k * (0.51 + 0.49 * peak))
        - e
        + 0.36 * np.maximum(k, 0) * peak * (moved - follow)
    )
    contact, hit, lift, group, rate, other = rattle_contacts(
        f, theta, age, force, np.random.default_rng(seed2)
    )
    flow = signal.lfilter([1], [1, -0.948], e)
    # A contact attenuates the passing excitation and strikes the air column.
    # Driving a damped response with the residual preserves polarity and vowel colour.
    edge = (lift - 1.17 * hit) * flow
    impact = signal.lfilter([0.9, -0.9], [1, -0.89], edge)
    response = signal.lfilter([0.17, 0, -0.17], [1, -1.50, 0.79], impact)
    opening = np.maximum(0.06, 1.18 - 1.24 * contact)
    rdelta = e * (opening - 1) + 0.60 * impact + 0.91 * response
    dr, dc = vocal_filter(np.stack([rdelta, cdelta]), filters)
    # Reinforce existing upper partials at the contact boundary.
    texture = x - low(x, 660)
    dr += texture * (0.33 * lift - 1.16 * hit - 0.42 * contact)
    dc += texture * 0.44 * k
    ramp = smooth(age / 0.031) * smooth(left / 0.032)
    rweight = (
        (0.78 + 0.22 * smooth(age / 0.125))
        * (0.42 + 0.69 * group)
        * (0.86 + 0.22 * force)
    )
    # A passing group briefly moves energy from the body toward the
    # singer's existing upper resonances. The dry pitch stays present.
    colour = low(x, 3700, 3) - low(x, 840, 3)
    mid = low(x, 1750, 3) - low(x, 520, 3)
    # Brief energy variations tied to the opening and closing edges.
    # Excite existing mid and upper-mid components most on re-opening.
    bias = 0.35 + 0.65 * group
    brush = (0.37 * mid + 0.53 * colour) * (0.03 + 0.97 * group)
    brush += 0.26 * (group - 0.45) * texture
    flick = low(1.03 * lift - 0.58 * hit - 0.56 * contact, 540)
    brush += 0.38 * bias * flick * (colour + 0.24 * mid)
    cbody = low(x, 2950, 3) - low(x, 550, 3)
    # Asymmetrical closures create discrete ticks and a local change of slope.
    # Couple them to vowel attacks and releases, including quiet syllables.
    fresh = 0.5 + 0.5 * peak
    low_mid = low(x, 1420, 3) - low(x, 370, 3)
    r, rlimit = guard(
        protect(dr, x, level, ref, "rattle") * rweight
        + 0.58 * bias * flick * (colour + 0.24 * mid),
        f,
        level,
        ref,
        0.234,
    )
    uneven = (
        protect(dc, x, level, ref, "creak")
        + 0.13 * fresh * k * cbody
        + 0.09 * (0.18 + 0.82 * peak) * k * low_mid
    )
    # A few re-attacks after a marked weakening of the glottal pulse.
    # A chosen closure tightens, briefly holds back and then releases.
    # Motion near the vowel edges requires less depth to produce a catch.
    g = np.random.default_rng(seed1.spawn(1)[0])
    count = len(marks)
    catches = np.zeros(count)
    i = 1
    while i < count - 1:
        if pulses["pulse_gain"][i] > 0.55 and pulses["pulse_gain"][i - 1] < -0.1:
            catches[i] = g.uniform(0.66, 1)
            i += max(3, int(g.uniform(0.016, 0.054) * f[marks[i]]))
        else:
            i += 1
    j = np.rint(theta).astype(int)
    pos = theta - j
    width = np.clip(0.0013 * f, 0.14, 0.38)
    snap = (
        catches[j]
        * np.exp(-0.5 * ((pos + 0.01) / width) ** 2)
        * smooth((0.48 - abs(pos)) / 0.16)
    )
    pre = np.interp(t + np.clip(0.95 * FS / f, 0.0035 * FS, 0.009 * FS), t, snap)
    pinch = np.clip(low(2.7 * pre, 135), 0, 1)
    catch = (0.80 * snap - 0.38 * pinch) * low(x, 2100, 3) + 0.45 * snap * colour
    c, climit = guard((uneven + 0.78 * catch) * weight, f, level, ref, 0.206)
    pulses["catch_depth"] = catches
    raw_effects = {
        "rattle": r + brush,
        "creak": c + (0.31 * cbody * smooth(abs(k)) + 0.115 * catch) * weight,
    }
    out = {}
    focus = gate * ramp
    mask = np.interp(np.arange(len(raw)) / 2.0, t, focus)
    for i, (name, change) in enumerate(raw_effects.items()):
        y = raw + signal.resample_poly(change, 2, 1)[: len(raw)] * mask * lanes[i]
        if not np.all(np.isfinite(y)):
            raise ValueError("Non-finite audio")
        out[name] = y
    traces = dict(
        time=t / FS,
        pitch=f,
        gate=gate,
        focus=focus,
        catch=snap,
        rattle_guard=rlimit,
        creak_guard=climit,
        creak_weight=weight,
        creak_pulse=k,
        shift_ms=delay * 1000 / FS,
        group=group,
        rate=rate,
        other_rate=np.gradient(other) * FS,
        opening=opening,
        contact=contact,
        hit=hit,
        release=lift,
        rattle_depth=lanes[0, ::2],
        creak_depth=lanes[1, ::2],
    )
    pulses.update(time=marks / FS, pitch=f[marks], gate=gate[marks])
    return out, {k: v[::12] for k, v in traces.items()}, pulses
