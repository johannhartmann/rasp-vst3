"""Additional Rattle renders. Preserve historical files and controls for A/B."""
import json
from types import SimpleNamespace
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal
from cvt_experiments import track_pitch
from render_phrase_motion import OUT, LEVEL, sha, matched, true_peak, metrics, ROOT, SR
from rattle_motion import render


def main():
    rows = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))['records']
    quiet = np.zeros(SR+1)
    assert all(not y.any() for y in render(quiet,np.ones(1001),np.ones_like(quiet)).values())
    results = []
    for row in rows:
        if row['variant']!='dry':
            continue
        take = row['take']
        path = ROOT/row['source']
        assert sha(path)==row['source_sha256']
        x,s = sf.read(path)
        assert s==SR and x.ndim==1
        folder = OUT/take
        curve = folder/'controls.csv'
        c = np.loadtxt(curve,delimiter=',',skiprows=1)[:,4]
        assert len(c)==len(x[::48])
        _,conf,track = track_pitch(signal.resample_poly(x,1,2))
        guard = np.interp(np.arange(len(x))/2,np.arange(len(conf)),conf)
        versions = render(x,c,guard)
        if take=='ah':
            assert all(np.array_equal(versions[k],v) for k,v in render(x,c,guard).items())
            assert all(np.array_equal(x,v) for v in render(x,0*c,guard).values())
        for key,z in versions.items():
            assert z.shape==x.shape and np.isfinite(z).all() and not np.array_equal(x,z)
            assert np.array_equal(x[guard==0],z[guard==0])
            m = metrics(x,z,SimpleNamespace(conf=conf,track=track))
            y,gain = matched(z,LEVEL)
            target = folder/(key+'.wav')
            sf.write(target,y,SR,subtype='PCM_24')
            a,sr = sf.read(target)
            peak = true_peak(a)
            level = pyln.Meter(SR).integrated_loudness(a)
            assert sr==SR and np.max(abs(a-y))<1.3e-7 and peak< -1. and abs(level-LEVEL)<.03
            print(take,key,round(peak,1),round(m['tracker_agreement_within_50_cents'],3),
                  round(m['difference_rms_relative_db'],1),flush=True)
            results.append(dict(file=target.relative_to(OUT).as_posix(),variant=key,take=take,
                                source=row['source'],source_sha256=row['source_sha256'],credit=row['credit'],
                                sha256=sha(target),controls_sha256=sha(curve),lufs=level,dbtp=peak,gain_db=gain,**m))
    (OUT/'rattle.json').write_text(json.dumps(dict(records=results,code={
        f:sha(ROOT/'research'/f) for f in ('rattle_motion.py','render_rattle.py')}),
        ensure_ascii=False,indent=2),encoding='utf8')


if __name__=='__main__':
    main()
