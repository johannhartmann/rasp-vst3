"""Offline effects on supplied human vocals; no musical content is generated.

Analysis is noncausal and is NOT a real-time VST implementation. Independent
rasp/growl controls modify source-derived partials or the LPC residual. The
input voice passes unchanged plus a gated difference. Rate oscillators are
control signals only; no independent audio oscillator or noise is added.
"""
from dataclasses import dataclass

import numpy as np
from scipy import signal, ndimage

RATE = 24000
ENV_RATE = 2000


def smoothstep(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3-2*x)


def onepole(x, seconds, rate):
    alpha = -np.expm1(-1/(seconds*rate))
    return signal.lfilter([alpha], [1, alpha-1], x, zi=[float(x[0])*(1-alpha)])[0]


def track_pitch(x, rate=RATE):
    """Clean-input ACF candidates with continuity; never tracks processed audio."""
    y = signal.resample_poly(x, 1, 3)
    sr = rate/3
    y = signal.sosfiltfilt(signal.butter(4, [65, 1400], btype='bandpass', fs=sr, output='sos'),y)
    size,hop=512,64  # 64 ms, 8 ms at 8 kHz
    padded=np.pad(y,(size//2,size//2))
    candidates=[]; times=[]; rms=[]
    for pos in range(0,len(y),hop):
        z=padded[pos:pos+size];z=z-z.mean()
        ac=signal.correlate(z,z,mode='full',method='fft')[size-1:]
        e=np.r_[0.,np.cumsum(z*z)]
        lags=np.arange(8,123)
        corr=ac[lags]/np.maximum(np.sqrt(e[size-lags]*(e[size]-e[lags])),1e-20)
        peaks,_=signal.find_peaks(corr)
        peaks=[p for p in peaks if 70<=sr/lags[p]<=900 and corr[p]>.35]
        best=max([corr[p] for p in peaks],default=0)
        peaks=[p for p in peaks if corr[p]>=max(.35,best-.16)]
        nodes=[]
        for p in peaks:
            if p==0 or p==len(corr)-1: continue
            d=corr[p-1]-2*corr[p]+corr[p+1]
            offset=np.clip(.5*(corr[p-1]-corr[p+1])/d,-.5,.5) if d < -1e-9 else 0.
            nodes.append((float(sr/(lags[p]+offset)),float(corr[p])))
        candidates.append(sorted(nodes,reverse=True)[:12] or [(0.,0.)])
        times.append(pos/sr);rms.append(float(np.sqrt(np.mean(z*z))))
    # Dynamic programming is local to contiguous periodic regions. A modest
    # bias toward the shortest similarly strong period avoids trivial multiples.
    costs=[]; backs=[]
    for i,ns in enumerate(candidates):
        freq=np.array([v[0] for v in ns]);q=np.array([v[1] for v in ns])
        emission=3*(1-q)+.035*np.log2(np.maximum(freq.max(),1)/np.maximum(freq,1))
        if i==0:
            costs.append(emission);backs.append(np.zeros(len(ns),int));continue
        prev=np.array([v[0] for v in candidates[i-1]])
        jump=abs(np.log2(np.maximum(freq[:,None],1)/np.maximum(prev[None,:],1)))
        transition=np.minimum(jump*.35,.7)
        transition[(freq[:,None]==0)|(prev[None,:]==0)]=0
        total=transition+costs[-1][None,:]
        parent=np.argmin(total,axis=1)
        costs.append(emission+total[np.arange(len(ns)),parent]);backs.append(parent)
    idx=int(np.argmin(costs[-1])); chosen=[]
    for i in range(len(candidates)-1,-1,-1):
        chosen.append(candidates[i][idx]);idx=int(backs[i][idx])
    chosen=np.array(chosen[::-1]);rms=np.array(rms);times=np.array(times)
    valid=(chosen[:,1]>.62)&(rms>max(1e-6,rms.max()*.015))
    if np.count_nonzero(valid)<4:
        pos=np.arange(len(x))/rate
        return np.full_like(x,160.),np.zeros_like(x),{'time_s':times,'f0_hz':np.full(len(times),160.),
            'confidence':np.zeros(len(times)),'rms':rms,'valid':np.zeros(len(times),bool)}
    # Fill gaps solely to keep a continuous analysis phase; effect gate closes.
    f=np.interp(times,times[valid],chosen[valid,0])
    f=ndimage.median_filter(f,size=3)
    conf=smoothstep((chosen[:,1]-.60)/.30)*smoothstep((rms/(rms.max()+1e-20)-.012)/.035)
    pos=np.arange(len(x))/rate
    fsample=np.interp(pos,times,f)
    csample=np.interp(pos,times,conf)
    return fsample,csample,{'time_s':times,'f0_hz':f,'confidence':conf,'rms':rms,'valid':valid}


def envelope_gate(conf,attack_ms,release_ms):
    # Envelope computation at 2 kHz. Fast rejection of uncertain input takes
    # precedence over the slower artistic release, preserving consonants.
    c=conf[::12]
    out=np.zeros_like(c);state=0.
    for i,v in enumerate(c):
        ms=attack_ms if v>state else (4. if v<.15 else release_ms)
        state += -np.expm1(-1/(ms*.001*ENV_RATE))*(v-state)
        out[i]=state
    gate=np.interp(np.arange(len(conf)),np.arange(len(c))*12,out)
    # Bound uncertain and silent samples despite the release tail.
    return gate*smoothstep(conf/.25)


def lpc_coefficients(z,order=18):
    z=(z-z.mean())*signal.windows.hann(len(z),sym=False)
    ac=signal.correlate(z,z,mode='full',method='fft')[len(z)-1:len(z)+order]
    if ac[0]<1e-14: return np.r_[1.,np.zeros(order)]
    ac[0]*=1.015
    a=np.array([1.]);err=ac[0]
    for n in range(1,order+1):
        k=-(ac[n]+np.dot(a[1:],ac[n-1:0:-1]))/max(err,1e-20)
        k=float(np.clip(k,-.94,.94))
        a=np.r_[a,0]+k*np.r_[0,a[::-1]]
        err*=1-k*k
    return a*.997**np.arange(order+1)


@dataclass(frozen=True)
class Settings:
    name: str
    group: str
    label: str
    rasp_db: float=0.
    rasp_band: int=50
    rasp_target: str='upper'
    low_grain: bool=False
    growl_depth: float=0.
    growl_rate: str='85'
    creak_depth: float=0.
    rattle_depth: float=0.
    attack_ms: float=15.
    release_ms: float=40.


def settings():
    specs=[Settings('dry','Original','Original')]
    for low in [False,True]:
        for band in [50,90]:
            for depth in [1,2,4]:
                specs.append(Settings(f'rasp_{depth}_{band}_'+('grain' if low else 'protected'),'Rasp',
                    f'Rasp {depth} dB · 15–{band} Hz · '+('mit tiefem Korn' if low else 'H1–H3 geschützt'),
                    rasp_db=depth,rasp_band=band,low_grain=low))
    for model,label in [('third','f₀/3'),('60','60 Hz'),('85','85 Hz'),('follow','50–110 Hz nachgeführt'),('lock','weich gekoppelt')]:
        for depth in [.15,.30]:
            specs.append(Settings(f'growl_{model}_{int(depth*100)}','Growl',f'Growl {label} · Tiefe {depth:.2f}',growl_depth=depth,growl_rate=model))
    for band in [50,90]:
        for depth in [2,4]:
            specs.append(Settings(f'rasp_{depth}_{band}_adaptive','Rasp · weiche Stimmen',
                f'Rasp {depth} dB · 15–{band} Hz · tiefe Pegel leicht mitbewegt',rasp_db=depth,rasp_band=band,rasp_target='adaptive'))
    for depth in [.08,.16]:
        specs.append(Settings(f'creak_{int(depth*100)}','Creaking',f'Creaking-Akzente · Tiefe {depth:.2f}',creak_depth=depth))
    for depth in [.12,.24]:
        specs.append(Settings(f'rattle_{int(depth*100)}','Rattle',f'Rattle-Gruppen · Tiefe {depth:.2f}',rattle_depth=depth))
    for depth in [.15,.30]:
        specs.append(Settings(f'combo_{int(depth*100)}','Kombination',f'Rasp 2 dB + Growl 85 Hz / {depth:.2f}',rasp_db=2,growl_depth=depth))
    for attack,release in [(15,100),(30,40),(30,100)]:
        specs.append(Settings(f'timing_{attack}_{release}','Einsatz',f'Kombination · Aufbau {attack} / Ausklang {release} ms',
                              rasp_db=2,growl_depth=.15,attack_ms=attack,release_ms=release))
    return specs


class Experiment:
    def __init__(self,audio,rate=48000):
        if rate!=48000 or audio.ndim!=1 or not np.isfinite(audio).all():
            raise ValueError('Expected finite mono 48 kHz input')
        self.original=np.asarray(audio,dtype=float)
        self.x=signal.resample_poly(self.original,1,2)
        self.f0,self.conf,self.track=track_pitch(self.x)
        self.phase=np.cumsum(2*np.pi*self.f0/RATE)
        self.gates={}
        self.partial_env=[]
        gesture_env=[]
        voiced=self.conf[::12]>.7
        # Conservative separation bandwidth derived from this recording,
        # unlike the old fixed 130–200 Hz pitch bound.
        confident=self.f0[self.conf>.6]
        bw=float(np.clip(np.percentile(confident,10)*.28,18,95)) if len(confident) else 40.
        self.bandwidth=bw
        self.gesture_bandwidth=float(np.clip(np.percentile(confident,10)*.44,24,120)) if len(confident) else 60.
        sos=signal.butter(4,bw,fs=ENV_RATE,output='sos')
        gesture_sos=signal.butter(4,self.gesture_bandwidth,fs=ENV_RATE,output='sos')
        for h in range(1,10):
            d=signal.resample_poly(2*self.x*np.exp(-1j*h*self.phase),1,12)
            self.partial_env.append(signal.sosfiltfilt(sos,d))
            gesture_env.append(signal.sosfiltfilt(gesture_sos,d))
        self.partial_env=np.asarray(self.partial_env)
        power=abs(np.asarray(gesture_env))**2+1e-14
        rel=10*np.log10(power[:3]/power[:3].sum(axis=0))
        upper=10*np.log10(power[5:].sum(axis=0)/power[2:5].sum(axis=0))
        self.motion={}
        for hi in [50,90]:
            filt=signal.butter(3,[15,hi],fs=ENV_RATE,btype='bandpass',output='sos')
            motion=signal.sosfiltfilt(filt,rel,axis=-1)
            umotion=signal.sosfiltfilt(filt,upper)
            for k in range(3):
                scale=max(.12,float(np.percentile(abs(motion[k,voiced]),85))) if voiced.any() else .12
                motion[k]=np.tanh(motion[k]/scale)
            uscale=max(.12,float(np.percentile(abs(umotion[voiced]),85))) if voiced.any() else .12
            umotion=np.tanh(umotion/uscale)
            self.motion[hi]=(motion,umotion)
        # Shared input-derived accent detector. Windows are algorithmic accents,
        # not claims about syllable meaning or manual annotations.
        rms=np.sqrt(np.maximum(signal.sosfiltfilt(signal.butter(2,18,fs=RATE,output='sos'),self.x**2),0))
        env=rms[::12]
        active=env[self.conf[::12]>.5]
        ref=max(float(np.percentile(active,60)),1e-8) if len(active) else 1e-8
        peaks,_=signal.find_peaks(env,distance=int(.22*ENV_RATE),prominence=.10*ref)
        peaks=[p for p in peaks if self.conf[::12][p]>.5 and env[p]>.4*ref]
        if not peaks:
            peaks=[int(np.argmax(env*self.conf[::12]))]
        self.accent_times=np.array(peaks)/ENV_RATE
        acc=np.zeros(len(env))
        for p in peaks:
            start=max(0,p-int(.025*ENV_RATE));end=min(len(acc),p+int(.14*ENV_RATE))
            acc[start:end]=np.maximum(acc[start:end],np.sin(np.linspace(0,np.pi,end-start))**2)
        self.accent=np.interp(np.arange(len(self.x)),np.arange(len(acc))*12,acc)
        rng=np.random.default_rng(20261230)
        knots=np.arange(0,len(self.x)+RATE//10,RATE//10)
        motion_rate=np.interp(np.arange(len(self.x)),knots,rng.uniform(55,95,len(knots)))
        self.rattle_phase=np.cumsum(2*np.pi*onepole(motion_rate,.035,RATE)/RATE)
        # Separate random groups, deterministic and derived from a gateable
        # control envelope; the random values never become an audio noise bed.
        groups=np.zeros(len(env))
        for t in np.arange(.08,len(self.x)/RATE,.19):
            t+=rng.uniform(-.05,.05)
            start=max(0,int(t*ENV_RATE));length=int(rng.uniform(.045,.13)*ENV_RATE)
            end=min(len(groups),start+length)
            if end>start:
                groups[start:end]=np.maximum(groups[start:end],rng.uniform(.4,1)*np.sin(np.linspace(0,np.pi,end-start))**2)
        self.groups=np.interp(np.arange(len(self.x)),np.arange(len(groups))*12,groups)
        self.rates={}
        for model in ['third','60','85','follow','lock']:
            if model=='third': hz=self.f0/3
            elif model in ('60','85'): hz=np.full_like(self.f0,float(model))
            else:
                target=np.clip(self.f0/4,50,110)
                base=onepole(target,.12,RATE)
                if model=='lock':
                    opts=self.f0[None,:]/np.arange(2,10)[:,None]
                    weights=np.exp(-.5*((opts-base)/7)**2)*((opts>=45)&(opts<=120))
                    target=np.sum(weights*opts,axis=0)/np.maximum(weights.sum(axis=0),1e-20)
                    target=np.where(weights.sum(axis=0)>1e-5,target,base)
                    base=onepole(base+.35*(target-base),.06,RATE)
                hz=base
            self.rates[model]=hz
        self.identity_error=0.

    def gate(self,spec):
        key=(spec.attack_ms,spec.release_ms)
        if key not in self.gates:
            self.gates[key]=envelope_gate(self.conf,*key)
        return self.gates[key]

    def rasp_difference(self,spec):
        if spec.rasp_db==0: return np.zeros_like(self.x)
        motion,upper=self.motion[spec.rasp_band]
        gesture=.65*(motion[2]-motion[0])+.35*upper
        gesture=np.tanh(gesture)
        # Complementary upper-partial groups, sharing a source-derived gesture.
        profiles=np.array([-.96,-.75,-.10,.96,.80,.35])[:,None]
        db=profiles*gesture*spec.rasp_db
        out=np.zeros_like(self.x)
        groups=[(np.arange(3,9),db)]
        if spec.rasp_target=='adaptive':
            profile=np.array([.30,-.60,.70,-.96,-.75,-.10,.96,.80,.35])[:,None]
            groups=[(np.arange(9),profile*gesture*spec.rasp_db)]
        if spec.low_grain:
            groups.append((np.arange(3),motion*.8))
        for indices,change in groups:
            tracks=self.partial_env[indices]
            power=abs(tracks)**2
            gains=10**(change/20)
            norm=np.sqrt((power*gains*gains).sum(axis=0)/np.maximum(power.sum(axis=0),1e-20))
            if spec.rasp_target=='adaptive':
                # With almost a single surviving partial, instantaneous energy
                # conservation would cancel its movement. Compensate only slow
                # level drift, explicitly allowing weak common AM here.
                norm=onepole(norm,.08,ENV_RATE)
            gains/=np.maximum(norm,1e-8)
            for idx,track,gain in zip(indices,tracks,gains):
                diff=(gain-1)*track
                up=signal.resample_poly(diff,12,1)[:len(self.x)]
                out+=np.real(up*np.exp(1j*(idx+1)*self.phase))
        return out*self.gate(spec)

    def modulator(self,spec):
        m=np.zeros_like(self.x)
        if spec.growl_depth:
            ph=np.cumsum(2*np.pi*self.rates[spec.growl_rate]/RATE)
            m+=spec.growl_depth*np.cos(ph)
        if spec.creak_depth:
            m+=spec.creak_depth*self.accent*np.cos(self.phase/2)
        if spec.rattle_depth:
            p=np.maximum(np.cos(self.rattle_phase),0)**4
            p=(p-3/16)/(13/16)
            m+=spec.rattle_depth*self.groups*p
        return m*self.gate(spec)

    def residual_differences(self,specs):
        active=[s for s in specs if s.growl_depth or s.creak_depth or s.rattle_depth]
        if not active: return {}
        mods=np.array([self.modulator(s) for s in active])
        size,hop,context=768,192,2048
        window=signal.windows.hann(size,sym=False)
        pad=size//2
        pre=signal.lfilter([1,-.78],[1],self.x)
        xp=np.pad(pre,(context+pad,pad+size))
        mp=np.pad(mods,((0,0),(context+pad,pad+size)))
        accum=np.zeros((len(active),len(self.x)+2*pad+size)); weight=np.zeros(accum.shape[1])
        max_pole=0.
        for pos in range(0,len(self.x)+pad,hop):
            segment=xp[pos:pos+context+size]
            a=lpc_coefficients(segment[context:])
            max_pole=max(max_pole,float(np.max(abs(np.roots(a)))))
            residual=signal.lfilter(a,[1],segment)
            # A meaningful round-trip check of the source/filter path.
            restored=signal.lfilter([1],a,residual)
            self.identity_error=max(self.identity_error,float(np.max(abs(restored-segment))))
            delta=signal.lfilter([1],a,mp[:,pos:pos+context+size]*residual[None,:],axis=-1)
            delta=signal.lfilter([1],[1,-.78],delta,axis=-1)[:,context:]
            accum[:,pos:pos+size]+=delta*window
            weight[pos:pos+size]+=window
        self.max_lpc_pole=max_pole
        assert max_pole<1 and self.identity_error<1e-7
        out=accum[:,pad:pad+len(self.x)]/np.maximum(weight[pad:pad+len(self.x)],1e-12)
        # A final input-confidence mask suppresses synthesis ringing into
        # consonants. Artistic attack/release was already applied pre-filter.
        guard=smoothstep(self.conf/.25)
        return {s.name:d*guard for s,d in zip(active,out)}

    def render_all(self,specs):
        residual=self.residual_differences(specs)
        results={}
        for spec in specs:
            d=self.rasp_difference(spec)+residual.get(spec.name,0.)
            up=signal.resample_poly(d,2,1)[:len(self.original)]
            # Avoid interpolation pre-ringing in regions rejected by analysis.
            guard=np.interp(np.arange(len(self.original))/2,np.arange(len(self.conf)),smoothstep(self.conf/.25))
            results[spec.name]=self.original+up*guard
            assert results[spec.name].shape==self.original.shape and np.isfinite(results[spec.name]).all()
        assert np.array_equal(results['dry'],self.original)
        # Independent controls must superpose at the raw, pre-normalization stage.
        assert np.max(abs(results['combo_15']-(results['rasp_2_50_protected']+results['growl_85_15']-self.original)))<1e-10
        assert np.max(abs(results['combo_30']-(results['rasp_2_50_protected']+results['growl_85_30']-self.original)))<1e-10
        return results
