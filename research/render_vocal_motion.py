"""Render the second offline series on human singing only."""
import json
from types import SimpleNamespace
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from render_cvt_experiments import ROOT, SOURCES, matched, metrics, sha, true_peak
from vocal_motion import SR, Voice, mix

OUT = ROOT/'build/vocal-motion'
TARGET = -26.
TAKES = SOURCES + [
    (f'mid{i}', f'EMVD {i} Mid', f'research/references/emvd/Singer{i}_ClearVoice_Mid_lyrics.wav',
     f'EMVD 1.0, Singer {i}, ClearVoice / Mid / lyrics, CC BY 4.0')
    for i in [11,20]]
PRESETS = dict(dry={}, rasp=dict(rasp=.87), growl=dict(growl=.81),
               blend=dict(rasp=.61,growl=.48), creak=dict(creak=1.), rattle=dict(rattle=.80))


def checks():
    quiet = np.zeros(SR+1)
    assert all(not np.any(v) for v in Voice(quiet).layers().values())
    x, sr = sf.read(ROOT/TAKES[0][2])
    assert sr == SR
    source = Voice(x[:SR+1])
    zeros = np.zeros_like(source.x)
    assert np.max(abs(source.excitation([zeros], [zeros+1]))) < 1e-10
    a, b = source.layers(), source.layers()
    assert all(np.array_equal(a[k],b[k]) for k in a)
    assert np.array_equal(mix(source.x,a),source.x)
    assert np.allclose(mix(source.x,a,1,1),mix(source.x,a,1)+mix(source.x,a,0,1)-source.x,
                       rtol=0,atol=1e-12)


def render():
    checks()
    OUT.mkdir(exist_ok=True,parents=True)
    records = []
    for take, label, file, credit in TAKES:
        folder = OUT/take
        folder.mkdir(exist_ok=True)
        path = ROOT/file
        digest = sha(path)
        x, sr = sf.read(path)
        assert sr == SR and x.ndim == 1
        v = Voice(x)
        layers = v.layers()
        for key, settings in PRESETS.items():
            raw = mix(x, layers, **settings)
            assert raw.shape == x.shape and np.isfinite(raw).all()
            assert np.array_equal(x,raw) == (key=='dry')
            assert np.array_equal(x[v.conf==0],raw[v.conf==0])
            y, gain = matched(raw, TARGET)
            target = folder/(key+'.wav')
            sf.write(target,y,SR,subtype='PCM_24')
            z, rate = sf.read(target)
            assert rate == SR and np.max(abs(y-z)) < 1.3e-7
            lufs = pyln.Meter(SR).integrated_loudness(z)
            peak = true_peak(z)
            assert abs(lufs-TARGET)<.03 and peak < -1.
            # The shared measurement helper expects a 24 kHz confidence curve.
            m = metrics(x,raw,SimpleNamespace(conf=v.conf[::2], track=v.track))
            records.append(dict(take=take, label=label, source=file, credit=credit, source_sha256=digest,
                                file=target.relative_to(OUT).as_posix(),sha256=sha(target),variant=key,
                                controls=settings,gain_db=gain,lufs=lufs,dbtp=peak,**m))
            print(take,key,round(lufs,2),round(peak,1),round(m['tracker_agreement_within_50_cents'],2),flush=True)
        assert sha(path)==digest
    (OUT/'manifest.json').write_text(json.dumps(dict(records=records,code={
        f:sha(ROOT/'research'/f) for f in ('vocal_motion.py','render_vocal_motion.py',
                                          'cvt_experiments.py','render_cvt_experiments.py')}),
        ensure_ascii=False,indent=2),encoding='utf8')


if __name__ == '__main__':
    render()
