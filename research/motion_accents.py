"""Hand-drawn control automation on existing human takes, using the rendered layers."""
import json
import numpy as np
import soundfile as sf
from render_vocal_motion import OUT, SR, PRESETS, TARGET, matched, sha, true_peak
from cvt_experiments import smoothstep
import pyloudnorm as pyln

# start, full, fade, end (s), peak rasp and growl; no change to voice timing
GESTURES = {
    'mid11': [(1.02,1.31,1.76,2.01,.81,.32),(3.36,3.55,3.91,4.27,.32,.88),
              (6.16,6.37,6.70,7.02,.64,.34),(9.90,10.36,10.65,11.02,.60,.24),
              (13.19,13.43,13.83,14.33,.68,.65)],
    'mid20': [(1.12,1.39,1.76,1.96,.6,.58),(2.43,2.59,2.84,3.07,.75,.32),
              (4.71,4.9,5.25,5.57,.51,.63),(10.58,10.78,11.21,11.42,.84,.27),
              (13.47,13.68,13.95,14.29,.57,.67)],
    'emvd_high': [(1.83,2.10,2.58,2.94,.76,.35),(4.16,4.32,4.58,4.84,.39,.66),
                  (5.74,6.24,6.90,7.22,.84,.18),(10.55,10.96,11.42,12.25,.25,.82),
                  (11.57,12.16,12.43,12.85,.70,.08)],
    'ah': [(.32,.68,1.13,1.66,.88,.12),(1.17,1.60,1.93,2.38,.26,.81)],
    'female': [(1.35,1.72,1.91,2.37,.48,.16),(3.76,3.98,4.32,4.72,.21,.42),
               (7.7,7.95,8.35,8.86,.42,.18),(11.87,12.12,12.42,12.81,.32,.28)],
    'emvd_low': [(1.,1.22,1.50,1.9,.45,.32),(6.06,6.26,6.69,6.88,.42,.43),
                 (8.12,8.36,8.57,8.85,.58,.21),(12.47,12.73,13.1,13.6,.41,.42)]
}


def render():
    manifest = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
    results = {}
    for take, gestures in GESTURES.items():
        def read(name):
            r = next(i for i in manifest['records'] if i['take']==take and i['variant']==name)
            f = OUT/r['file']
            assert sha(f)==r['sha256']
            return sf.read(f)[0]*10**(-r['gain_db']/20)
        x = read('dry')
        t = np.arange(len(x))/SR
        y = x.copy()
        for j,key in enumerate(['rasp','growl']):
            control = np.zeros_like(x)
            for start,full,fade,end,*peaks in gestures:
                assert 0<=start<full<=fade<end<=len(x)/SR
                control += peaks[j]*smoothstep((t-start)/(full-start))*smoothstep((end-t)/(end-fade))
            assert control.max()<=1
            y += control*(read(key)-x)/PRESETS[key][key]
        z, gain = matched(y,TARGET)
        path = OUT/take/'accents.wav'
        sf.write(path,z,SR,subtype='PCM_24')
        a,s = sf.read(path)
        peak = true_peak(a)
        level = pyln.Meter(SR).integrated_loudness(a)
        assert s==SR and len(a)==len(x) and peak< -1. and abs(level-TARGET)<.03
        results[take] = dict(gestures=gestures,lufs=level,dbtp=peak,gain_db=gain,sha256=sha(path))
    (OUT/'accents.json').write_text(json.dumps(results,indent=2),encoding='utf8')


if __name__ == '__main__':
    render()
