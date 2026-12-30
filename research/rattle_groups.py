"""Second rattle option, grouping faster irregular contact into distinct attacks."""
import json
import numpy as np
from scipy import signal
import soundfile as sf
from cvt_experiments import smoothstep
from vocal_motion import low, rms, SR
from render_phrase_motion import OUT, LEVEL, sha, matched, true_peak
import pyloudnorm as pyln


def grouped(x, delta, envelope, seed=528):
    rng = np.random.default_rng(seed)
    n = np.arange(len(x))
    def motion(step):
        knots = np.arange(0,len(n)+step,step)
        return np.interp(n,knots,rng.uniform(-1,1,len(knots)))
    w = np.interp(n,np.arange(len(envelope))*48,envelope)
    # Distinct large gestures surround the small irregular contacts.
    w = smoothstep(w/.57)
    rate = (16.-8.8*w)*(1+.23*motion(5400)+.17*motion(1800))
    ph = np.cumsum(2*np.pi*rate/SR)
    beat = np.cos(ph)+.28*np.sin(2*ph)
    hit = smoothstep((beat+.45)/1.44)
    body = low(x,4800)
    upper = signal.sosfiltfilt(signal.butter(2,[900,3300],fs=SR,btype='bandpass',output='sos'),x)
    ref = max(1e-8,np.percentile(rms(x,14),95))
    sat = np.tanh(2.4*body/(.08*ref+rms(x,12)))*rms(x,12)
    bite = upper+1.55*(sat-low(sat,820))
    # Use the measured effect energy as a second mask for consonants.
    voiced = smoothstep(rms(delta,23)/(.16*rms(x,22)+.014*ref))
    # Alternate vowel resonance across contacts instead of pulsing the
    # entire fundamental at the slower grouping rate.
    def band(hz, q):
        b,a = signal.iirpeak(hz,q,fs=SR)
        return signal.filtfilt(b,a,sat+.56*body)
    open_vowel = band(1120,2.4)+.74*band(2780,2.5)
    close_vowel = band(620,2.2)+.55*band(1690,3.0)
    colour = (1.7*hit-.45)*open_vowel+(.61-1.6*hit)*close_vowel
    return (.56+.62*hit)*delta+w*voiced*((hit-.52)*.58*body+hit*.53*bite+.92*colour)


def render():
    rows = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))['records']
    results = {}
    for row in rows:
        if row['variant']!='rattle':
            continue
        take = row['take']
        folder = OUT/take
        def read(r):
            f = OUT/r['file']
            assert sha(f)==r['sha256']
            return sf.read(f)[0]*10**(-r['gain_db']/20)
        x = read(next(r for r in rows if r['variant']=='dry' and r['take']==take))
        d = read(row)-x
        c = np.loadtxt(folder/'controls.csv',delimiter=',',skiprows=1)[:,4]
        diff = grouped(x,d,c)
        assert np.isfinite(diff).all() and len(diff)==len(x)
        y, gain = matched(x+diff,LEVEL)
        path = folder/'gruppen.wav'
        sf.write(path,y,SR,subtype='PCM_24')
        a,s = sf.read(path)
        peak = true_peak(a)
        level = pyln.Meter(SR).integrated_loudness(a)
        assert s==SR and len(a)==len(x) and peak< -1. and abs(level-LEVEL)<.03
        results[take] = dict(lufs=level,dbtp=peak,gain_db=gain,sha256=sha(path))
    (OUT/'gruppen.json').write_text(json.dumps(results,indent=2),encoding='utf8')


if __name__ == '__main__':
    render()
