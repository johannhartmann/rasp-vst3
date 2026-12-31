"""Build the nine level-matched reference sets for the listening tests."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

from phrase_motion import PhrasedVoice, SR
from reference_analysis import track_pitch
from vocal_motion import mix

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'build/phrase-motion'
SINGERS = [
    ('ah','Familiar Ah','examples/input/ahh.wav','hy96, ahh.wav, CC0; existing project vocal'),
    ('emvd_low','EMVD 2 · low phrase','research/references/emvd/Singer2_ClearVoice_Low_lyrics.wav','EMVD 1.0, Singer 2, ClearVoice / Low / lyrics, author rank 2; CC BY 4.0'),
    ('emvd_high','EMVD 3 · high phrase','research/references/emvd/Singer3_ClearVoice_High_lyrics.wav','EMVD 1.0, Singer 3, ClearVoice / High / lyrics, author rank 2; CC BY 4.0'),
    ('female','Female vocal phrase','research/references/clean_female_soft_melody.mp3','buggly, feminine singing gibberish soft melody, CC0; phone recording, clean suitability pending listening'),
] + [
    (f'mid{i}', f'EMVD {i} Mid', f'research/references/emvd/Singer{i}_ClearVoice_Mid_lyrics.wav',
     f'EMVD 1.0, Singer {i}, ClearVoice / Mid / lyrics, CC BY 4.0')
    for i in [11,20]] + [
    (f'high{i}',f'EMVD {i} High',f'research/references/emvd/Singer{i}_ClearVoice_High_lyrics.wav',
     f'EMVD 1.0, Singer {i}, ClearVoice / High / lyrics, CC BY 4.0')
    for i in [8,18,24]]
LEVEL = -26.
DEPTHS = dict(dry=0.,auto=1.,rasp=.94,growl=.90,creak=.73,rattle=.85)


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def db(x): return float(20*np.log10(max(float(x),1e-15)))
def true_peak(x): return db(np.max(abs(signal.resample_poly(x,4,1))))


def matched(x,target):
    meter=pyln.Meter(48000)
    gain=0.
    for _ in range(10):
        error=target-meter.integrated_loudness(x*10**(gain/20))
        if abs(error)<.01: break
        gain+=error
    y=x*10**(gain/20)
    if true_peak(y)>-1:
        raise ValueError('Not enough common-target true-peak headroom')
    return y,gain


def metrics(x,y,exp):
    delta=y-x
    conf=np.interp(np.arange(len(x))/2,np.arange(len(exp.conf)),exp.conf)
    quiet=conf<.02
    # Independent tracking of output; compare against the input on exactly the
    # same frame grid. This catches octave jumps but does not judge naturalness.
    _,_,ot=track_pitch(signal.resample_poly(y,1,2))
    it=exp.track
    assert len(ot['f0_hz'])==len(it['f0_hz'])
    source_good=it['confidence']>.85
    accepted=source_good&(ot['confidence']>.5)
    cents=1200*np.log2(ot['f0_hz'][accepted]/it['f0_hz'][accepted])
    agreement=np.count_nonzero(abs(cents)<50)/max(np.count_nonzero(source_good),1)
    return {'difference_rms_relative_db':db(np.linalg.norm(delta)/max(np.linalg.norm(x),1e-20)),
            'rejected_input_max_difference':float(np.max(abs(delta[quiet]))) if quiet.any() else None,
            'input_confident_frames':int(source_good.sum()),
            'output_tracking_coverage':float(accepted.sum()/max(source_good.sum(),1)),
            'tracker_agreement_within_50_cents':float(agreement),
            'tracker_abs_cents_p50_p95':np.percentile(abs(cents),[50,95]).tolist() if len(cents) else None,
            'raw_peak_dbfs':db(max(abs(y)))}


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
                                          'vocal_motion.py','reference_analysis.py')}),
        ensure_ascii=False,indent=2),encoding='utf8')


if __name__ == '__main__':
    render()
