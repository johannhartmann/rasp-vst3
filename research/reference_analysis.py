"""Pitch, gating and vocal tract analysis for the offline listening references."""
import numpy as np
from scipy import signal, ndimage

RATE = 24000
ENV_RATE = 2000


def smoothstep(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3-2*x)


def track_pitch(x, rate=RATE):
    """Track autocorrelation candidates with continuity across frames."""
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
