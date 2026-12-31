"""Noncausal, audio-driven vocal gestures. Rates and envelopes never feed audio directly."""
import numpy as np
from scipy import ndimage, signal
from reference_analysis import smoothstep
from vocal_motion import SR, Voice, low, rms


def gestures(v):
    """Segment at low voicing, energy troughs and strong changes of pitch at 1 ms."""
    level = v.level[::48]
    env = ndimage.gaussian_filter1d(level, 23)
    voiced = v.gate[::48]
    ref = max(1e-7, np.percentile(level, 94))
    use = (voiced > .35) & (env > .10*ref)
    use = ndimage.binary_closing(use, structure=np.ones(48))
    # Fold brief octave errors out of boundary detection only.
    pitch = np.log2(v.f[::48])
    jump = np.diff(pitch)
    pitch = ndimage.gaussian_filter1d(np.r_[0.,np.cumsum(jump-np.round(jump))], 24)
    speed = abs(np.gradient(pitch))*1000
    troughs = signal.find_peaks(-env, distance=180, prominence=.16*ref)[0]
    troughs = troughs[env[troughs]<.56*ndimage.maximum_filter1d(env,401)[troughs]]
    changes = signal.find_peaks(speed, distance=200, height=2.3)[0]
    changes = changes[env[changes]<.74*ndimage.maximum_filter1d(env,401)[changes]]
    cuts = np.unique(np.r_[troughs, changes])
    regions = []
    for sl, in ndimage.find_objects(ndimage.label(use)[0]):
        boundary = sl.start
        for end in [*cuts[(cuts>sl.start+148) & (cuts<sl.stop-148)], sl.stop]:
            width = end-boundary
            if width < 145:
                continue
            part = slice(boundary,end)
            stable = np.mean(voiced[part]*(.5+.5*np.exp(-speed[part])))
            force = min(1.,np.percentile(env[part],72)/ref)
            score = .40*force + .35*min(1.,width/560) + .25*stable
            regions.append((boundary,end,score))
            boundary = end
    controls = np.zeros((5,len(level)))
    for i,(l,r,score) in enumerate(regions):
        span = r-l
        z = np.arange(span)
        pressure = .18+.82*smoothstep((score-.35)/.48)
        # One peak per sustained region with an unprocessed start and release.
        width = min(span,2290)
        center = min(.50*span + min(.06*span, 45), 1145)
        bump = smoothstep((z-center+.5*width)/(.23*width))
        bump *= smoothstep((center+.46*width-z)/(.31*width))
        force = np.clip(env[l:r]/ref,0,1)
        # A following long vowel can take the stress from its lead-in.
        following = i+1<len(regions) and regions[i+1][0]-r<205 and regions[i+1][2]>score-.08
        shape = bump*(.70+.30*force)*pressure*(.48 if following and span<980 else 1.)
        controls[0,l:r] = shape
        controls[1,l:r] = shape*(.34+.66*smoothstep((span-165)/290))
        # Weak creak where pressure falls or at a renewed vocal onset.
        tail = np.exp(-((span-z-min(.32*span,163))/min(.24*span,122))**2)
        onset = np.exp(-((z-91)/74)**2)
        renewed = i==0 or l-regions[i-1][1]>75
        controls[2,l:r] = np.maximum(.78*onset*renewed,tail)*smoothstep((span-175)/305)
        controls[3,l:r] = shape*smoothstep((span-190)/390)
        # Rolling onset, then finer grain as the vowel resolves.
        controls[4,l:r] = smoothstep((z-center+.21*width)/(.43*width))
    return ndimage.gaussian_filter1d(controls,9,axis=1), regions


class PhrasedVoice(Voice):
    def layers(self):
        ctrl, self.regions = gestures(self)
        self.controls = ctrl
        rasp, growl, creak, rattle, transition = [
            np.interp(np.arange(len(self.x)),np.arange(len(c))*48,c) for c in ctrl]
        self.rng = np.random.default_rng(self.seed+1)
        rough = self.motion(420)
        air = self.motion(1950)
        wobble = self.motion(53)
        rag = (.50*np.cos(self.phase*.5+1.65*self.wide+.55*self.fast)
               + .53*self.fast+.94*rough)
        # Quasi-periodic with a varying pulse shape. More upper-band friction
        # at the peak, less coherent low AM than the previous fixed setting.
        hz = np.clip(44+.07*low(self.f,3),48,85)
        rollphase = np.cumsum(2*np.pi*hz*(1+.18*self.wide+.19*self.breath+.13*wobble)/SR)
        roll = np.cos(rollphase)+(.30+.24*self.wide)*np.cos(2*rollphase+.65)
        roll += .30*rough + .22*self.fast
        sub = np.cos(.5*self.phase+.62*self.wide+.24*self.fast)
        # Short clusters, irregular timing, slowing toward the accent peak.
        rate = (59-37*rattle)*(1+.31*self.wide+.30*self.breath+.20*wobble)
        phase = np.cumsum(2*np.pi*rate/SR)
        depth = .79+.33*self.breath+.25*self.wide
        hits = depth*(2.25*np.maximum(np.cos(phase+.16*wobble),0)**2-.56)
        flutter = depth*np.sin(phase+.45*rough)
        rd, gd, cd, td = self.excitation(
            [.095*rag+.071*air, .15*np.sin(rollphase)+.055*air+.082*rough,
             .24*sub+.09*rough, .39*flutter+.16*rough],
            [1+.69*rag+.52*air, 1+.92*roll+.24*air,
             1+1.19*sub+.33*rough, 1+1.3*hits+.42*air])
        def shape(d, weight):
            return d-weight*low(d,640)
        h = self.bright + 1.45*self.edge
        carrier = low(self.x, 5600)
        guard = self.gate*smoothstep(self.conf/.25)
        raw = dict(
            rasp=1.1*shape(rd,.68)+(.68+.53*rag)*h,
            growl=1.10*shape(gd,.40)+(.33+.44*roll)*h+.16*rd,
            creak=shape(cd,.26)+(.30+.43*sub)*h+.20*sub*carrier,
            rattle=.69*shape(td,.44)+(.96+.98*hits)*h+.26*hits*carrier+.43*rd
                   +flutter*(self.bright-1.6*self.edge))
        out = {}
        ref = max(1e-7,np.percentile(self.level,94))
        for key,d in raw.items():
            peak = ndimage.maximum_filter1d(abs(d),size=1441)
            budget = (3.8 if key=='rattle' else 2.65)*(self.level+.04*ref)
            tapered = d*guard*np.clip(low(np.minimum(1.,budget/(peak+1e-12)),38),0,1)
            # Limit only the added component on highly resonant vowels.
            ratio = 1.02 if key=='rattle' else .78
            ceiling = ratio*(rms(self.x,8)+.035*ref)
            reduction = np.minimum(1.,ceiling/rms(tapered,8))
            out[key] = tapered*np.clip(low(reduction,18),0,1)
        # A breathy, nearly sinusoidal vowel needs a lighter touch.
        presence = rms(self.x-low(self.x,790),6)/(rms(self.x,6)+.025*ref)
        weight = .50+.50*smoothstep((presence-.065)/.29)
        # Already bright, projected vowels need less additional rasp.
        weight *= 1-.22*smoothstep((presence-.55)/.27)
        growl *= .73+.27*smoothstep((self.f-160)/105)
        # Bound the total effect energy on sustained high-effort performances.
        # Measure against voiced audio only, excluding breaths and silences.
        reference = np.sum((self.x*guard)**2)
        self.trims = {}
        self.weights = dict(rasp=rasp*weight, growl=growl*weight,
                            creak=creak*weight, rattle=rattle*weight)
        for key, bound in dict(rasp=.39,growl=.39,creak=.26,rattle=.42).items():
            energy = np.sum((out[key]*self.weights[key])**2)
            trim = min(1., bound*np.sqrt(reference/(energy+1e-20)))
            self.weights[key] *= trim
            self.trims[key] = float(trim)
        layers = {k:out[k]*w for k,w in self.weights.items()}
        self.auto_rasp = .40+.35*transition
        self.auto_growl = (.79-.56*transition)*(.63+.37*weight)
        layers['auto'] = layers['growl']*self.auto_growl + layers['rasp']*self.auto_rasp
        return layers
