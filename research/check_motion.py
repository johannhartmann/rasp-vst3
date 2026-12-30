"""Check the sung partials at the dry pitch, independently of octave tracking."""
import json
from pathlib import Path
import numpy as np
from scipy import signal
import soundfile as sf
from cvt_experiments import track_pitch
from render_vocal_motion import OUT, SR, TAKES, sha


def check():
    records = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))['records']
    results = {}
    for key, *_ in TAKES:
        folder = OUT/key
        x, sr = sf.read(folder/'dry.wav')
        assert sr == SR
        f, c, _ = track_pitch(signal.resample_poly(x,1,2))
        # Sample at the dry instantaneous phase to follow vibrato and slides.
        phase = np.cumsum(2*np.pi*f/(SR/2))
        centers = np.arange(600,len(f)-600,240)
        centers = centers[c[centers]>.85]
        idx = centers[:,None]+np.arange(-600,600)
        window = np.hanning(1200)
        weights = [np.exp(-1j*k*phase[idx])*window for k in (1,2,3)]

        def energy(z):
            samples = signal.resample_poly(z,1,2)[idx]
            return sum(abs(np.einsum('ij,ij->i',samples,w))**2 for w in weights)

        dry = energy(x)
        use = dry > .01*dry.max()
        for row in records:
            if row['take']!=key:
                continue
            path = OUT/row['file']
            assert sha(path)==row['sha256']
            y, sr = sf.read(path)
            assert sr==SR and y.shape==x.shape
            ratio = 10*np.log10(np.maximum(energy(y)[use],1e-18)/dry[use])
            results[row['file']] = dict(frames=len(ratio),
                h123_db_p10_p50_p90=np.percentile(ratio,[10,50,90]).tolist())
            print(row['file'],np.round(np.percentile(ratio,[10,50,90]),1))
    (OUT/'partials.json').write_text(json.dumps(results,indent=2),encoding='utf8')


if __name__ == '__main__':
    check()
