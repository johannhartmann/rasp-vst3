"""Noncausal vocal roughness trials. All sound comes from the input singer."""
import numpy as np
from scipy import signal, ndimage
from cvt_experiments import smoothstep, track_pitch, envelope_gate, lpc_coefficients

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

    def layers(self):
        local = rms(self.x, 2)
        amount = smoothstep((rms(self.x, 9)/(.13*local.max()+local)-.25)/.79)
        # Track the inside of a sung stretch, bridging tiny confidence dips.
        use = (self.gate[::48]>.44) & (self.level[::48]>.085*local.max())
        use = ndimage.binary_closing(use, structure=np.ones(55), border_value=0)
        idx = np.arange(len(use))
        attack = idx-np.maximum.accumulate(np.where(use,0,idx))
        release = np.minimum.accumulate(np.where(use,len(use),idx)[::-1])[::-1]-idx
        inside = smoothstep((attack-40)/290)*smoothstep((release-28)/220)
        inside = np.interp(np.arange(len(self.x)),idx*48,inside)
        a = self.gate*(.23+.77*amount)*(.9+.16*self.breath)*(.63+.55*inside)
        rate = np.clip(low(self.f, 3)*.075+39, 43, 82)
        ph = np.cumsum(2*np.pi*rate*(1+.25*self.wide+.18*self.breath)/SR)
        roll = np.cos(ph) + .47*np.cos(2*ph+.7) + .18*np.cos(3*ph+.5)
        slow = np.cos(.5*self.phase+.4*self.wide)
        scrap = np.cos(self.phase*.5+1.65*self.wide+.55*self.fast)
        self.rng = np.random.default_rng(self.seed+1)
        grit = self.motion(420)
        rag = .50*scrap+.53*self.fast+.94*grit
        # A burst accelerates and relaxes within the sustained vowel.
        burst = smoothstep((attack-90)/165)*smoothstep((release-45)/115)
        burst *= np.exp(-((attack-470)/385)**2)
        burst = np.interp(np.arange(len(self.x)),idx*48,burst)
        clicks = np.cumsum(2*np.pi*(54-31*burst+9*self.breath+8*self.wide)/SR)
        pops = 2.8*np.maximum(np.cos(clicks+.21*self.fast),0)**3-.57
        fleck = self.motion(1950)
        rd, gd, cd, td = self.excitation(
            [.095*rag+.071*fleck, .13*np.sin(ph)+.06*fleck, .135*slow, .3*np.sin(clicks)+.12*grit],
            [1+.69*rag+.52*fleck, 1+.8*roll+.29*grit+.29*fleck,
             1+1.1*slow+.21*grit, 1+1.3*pops])
        def shape(d, weight):
            return d-weight*low(d,640)
        h = self.bright + 1.45*self.edge
        bend = np.abs(low(np.log2(self.f),14)-low(np.log2(self.f),2.5))
        # Localise the octave contrast near vowel edges and bends.
        edge = np.maximum(np.exp(-((attack-86)/56)**2),np.exp(-((release-110)/72)**2))
        ends = np.interp(np.arange(len(self.x)),idx*48,edge*use)
        ends = np.maximum(ends,.76*smoothstep((bend-.045)*10))
        diffs = dict(
            rasp=a*(1.10*shape(rd,.68)+(.68+.53*rag)*h),
            growl=a*(1.07*shape(gd,.27)+(.14+.33*roll)*h+.12*rd),
            creak=self.gate*(.025+.94*ends)*(.91*shape(cd,.35)+.22*h),
            rattle=self.gate*burst*(.61+.39*amount)*(.94*td+(.65+.5*pops)*h),
        )
        guard = smoothstep(self.conf/.25)
        # A sparse pulse group can otherwise dominate even a full vowel.
        # Taper only the added component with a smooth local peak budget.
        layers = {}
        for key, value in diffs.items():
            peak = ndimage.maximum_filter1d(abs(value), size=2401)
            budget = (3.6 if key == 'rattle' else 2.45)*(self.level+.04*local.max())
            limit = np.minimum(1., budget/(peak+1e-12))
            layers[key] = value*guard*np.clip(low(limit, 40),0,1)
        return layers


def mix(x, layers, rasp=0., growl=0., creak=0., rattle=0.):
    """Linear controls before the static gain used for auditioning."""
    return (x + rasp*layers['rasp'] + growl*layers['growl']
            + creak*layers['creak'] + rattle*layers['rattle'])
