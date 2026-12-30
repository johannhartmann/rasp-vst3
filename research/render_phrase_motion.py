"""Render and audit the automatic accents separately from the earlier manual series."""
import json
from types import SimpleNamespace
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from phrase_motion import PhrasedVoice, SR
from render_vocal_motion import ROOT, TAKES, sha, matched, true_peak, metrics, mix

OUT = ROOT/'build/phrase-motion'
SINGERS = TAKES + [
    (f'high{i}',f'EMVD {i} High',f'research/references/emvd/Singer{i}_ClearVoice_High_lyrics.wav',
     f'EMVD 1.0, Singer {i}, ClearVoice / High / lyrics, CC BY 4.0')
    for i in [8,18,24]]
LEVEL = -26.
DEPTHS = dict(dry=0.,auto=1.,rasp=.94,growl=.90,creak=.73,rattle=.85)


def audit():
    x = np.zeros(SR+1)
    assert all(not np.any(y) for y in PhrasedVoice(x).layers().values())
    x, sr = sf.read(ROOT/SINGERS[0][2])
    assert sr==SR
    v = PhrasedVoice(x)
    layers = v.layers()
    assert len(v.regions)==1, 'Do not split steady vibrato into individual events'
    assert all(np.array_equal(y,layers[k]) for k,y in v.layers().items())
    assert np.array_equal(mix(x,layers),x)
    assert np.allclose(mix(x,layers,1,1),mix(x,layers,1)+mix(x,layers,0,1)-x,rtol=0,atol=1e-12)


def render():
    audit()
    rows = []
    meter = pyln.Meter(SR)
    for take,label,file,credit in SINGERS:
        folder = OUT/take
        folder.mkdir(exist_ok=True,parents=True)
        path = ROOT/file
        digest = sha(path)
        x,s = sf.read(path)
        assert s==SR and x.ndim==1
        v = PhrasedVoice(x)
        layers = v.layers()
        auto = mix(x,layers,v.auto_rasp,v.auto_growl)
        assert np.allclose(auto,x+layers['auto'],atol=1e-12,rtol=0)
        weights = {k:w[::48] for k,w in v.weights.items()}
        weights['auto_rasp'] = weights['rasp']*v.auto_rasp[::48]
        weights['auto_growl'] = weights['growl']*v.auto_growl[::48]
        np.savetxt(folder/'controls.csv',np.column_stack([np.arange(len(weights['rasp'])),*weights.values()]),
                   fmt='%.5f',delimiter=',',header='ms,'+','.join(weights),comments='')
        for k,depth in DEPTHS.items():
            raw = x if k=='dry' else x+depth*layers[k]
            assert raw.shape==x.shape and np.isfinite(raw).all()
            assert np.array_equal(raw[v.conf==0],x[v.conf==0])
            assert np.array_equal(raw,x)==(k=='dry'),(take,k)
            try:
                y,gain = matched(raw,LEVEL)
            except ValueError:
                print(take,k,'peak at target',true_peak(raw)+LEVEL-meter.integrated_loudness(raw))
                raise
            f = folder/(k+'.wav')
            sf.write(f,y,SR,subtype='PCM_24')
            z,sr = sf.read(f)
            level = meter.integrated_loudness(z)
            peak = true_peak(z)
            assert sr==SR and len(z)==len(x) and peak< -1. and abs(level-LEVEL)<.03
            assert np.max(abs(z-y))<1.3e-7
            m = metrics(x,raw,SimpleNamespace(conf=v.conf[::2], track=v.track))
            rows.append(dict(take=take,label=label,source=file,source_sha256=digest,credit=credit,
                             variant=k,file=f.relative_to(OUT).as_posix(),sha256=sha(f),gain_db=gain,
                             depth=depth,trims=v.trims,lufs=level,dbtp=peak,**m))
            print(take,k,round(peak,1),round(m['tracker_agreement_within_50_cents'],2),
                  round(m['difference_rms_relative_db'],1),flush=True)
        assert sha(path)==digest
    (OUT/'manifest.json').write_text(json.dumps(dict(records=rows,code={
        f:sha(ROOT/'research'/f) for f in ('phrase_motion.py','render_phrase_motion.py',
                                          'vocal_motion.py','cvt_experiments.py',
                                          'render_cvt_experiments.py','render_vocal_motion.py')}),
        ensure_ascii=False,indent=2),encoding='utf8')


if __name__ == '__main__':
    render()
