"""Noncausal vocal roughness trials. All sound comes from the input singer."""
import numpy as np
from scipy import signal
from reference_analysis import track_pitch, envelope_gate, lpc_coefficients

SR = 48000


def low(x, hz, order=2):
    return signal.sosfiltfilt(signal.butter(order, hz, fs=SR, output='sos'), x)


def rms(x, hz):
    return np.sqrt(np.maximum(0., low(x*x, hz)) + 1e-16)


class Voice:
    """Analyse once. Control oscillators and stochastic gestures never feed audio directly."""

    def __init__(self, x, seed=287):
        if x.ndim != 1 or len(x) < SR//2 or not np.isfinite(x).all():
            raise ValueError('Expected a finite mono take at 48 kHz, at least 0.5 s')
        self.x = x
        f, conf, self.track = track_pitch(signal.resample_poly(x, 1, 2))
        t = np.arange(len(x))
        self.f = np.interp(t, 2*np.arange(len(f)), f)
        self.phase = np.cumsum(2*np.pi*self.f/SR)
        self.conf = np.interp(t, 2*np.arange(len(f)), conf)
        self.gate = np.interp(t, 2*np.arange(len(f)), envelope_gate(conf, 24, 55))
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.level = rms(x, 15)
        ref = max(1e-7, np.percentile(self.level, 91))
        # Keep the singer's original low partials. Add bite using a bounded
        # asymmetric closure curve driven by the existing voiced waveform.
        body = low(x, 3600, 4)
        head = body-low(body, 820)
        norm = self.level+.06*ref
        z = body/norm
        sat = (np.tanh(1.7*z+.27)-np.tanh(.27))*norm
        self.edge = sat-low(sat, 930)
        self.bright = head*(.55*np.minimum(3., norm/(rms(head, 14)+.13*ref)))
        self.wide = self.motion(24)
        self.fast = self.motion(125)
        self.breath = self.motion(5)

    def motion(self, rate):
        spacing = round(SR/rate)
        knots = np.arange(0, len(self.x)+spacing, spacing)
        y = np.interp(np.arange(len(self.x)), knots, self.rng.standard_normal(len(knots)))
        return np.tanh(low(y, rate))

    def excitation(self, shifts, amps):
        # Time-displace the inverse-filtered excitation, then reapply the
        # changing vocal-tract filter with a warm-up region before each frame.
        n = len(self.x)
        hop, size, context = 192, 768, 1024
        pre = signal.lfilter([1,-.85], [1], signal.resample_poly(self.x, 1, 2))
        p = size//2
        lookahead = 48  # 2 ms for negative shifts, including the final frame
        pad = (context+p, size+p+lookahead)
        xp = np.pad(pre, pad)
        shifts = np.pad(np.array(shifts)[:, ::2]*24, ((0,0),pad))
        amps = np.pad(np.array(amps)[:, ::2], ((0,0),pad))
        out = np.zeros_like(amps)
        win = signal.windows.hann(size, sym=False)*.5
        indices = np.arange(context+size+lookahead)
        assert np.max(np.abs(shifts)) < lookahead
        for i in range(0,len(pre)+p,hop):
            sl = slice(i,i+context+size+lookahead)
            frame = xp[sl]
            co = lpc_coefficients(frame[context:context+size])
            e = signal.lfilter(co,[1],frame)
            warped = np.interp(indices-shifts[:,sl], indices, e)
            delta = signal.lfilter([1],co,warped*amps[:,sl]-e)
            out[:,i:i+size] += delta[:,context:context+size]*win
        out = signal.lfilter([1],[1,-.85],out[:,p:p+len(pre)])
        return signal.resample_poly(out, 2, 1, axis=-1)[:,:n]


def mix(x, layers, rasp=0., growl=0., creak=0., rattle=0.):
    """Linear controls before the static gain used for auditioning."""
    return (x + rasp*layers['rasp'] + growl*layers['growl']
            + creak*layers['creak'] + rattle*layers['rattle'])
