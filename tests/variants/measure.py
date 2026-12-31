"""Local-only ablation runs for the analysis rate and release anticipation."""
from pathlib import Path
import subprocess
import sys
import numpy as np
import soundfile as sf

exe=Path(sys.argv[1]).resolve()
out=exe.parent
for take,start in [('ah',0),('mid11',1),('emvd_high',10.5)]:
    path=Path('build/phrase-motion')/take/'dry.wav'
    x,rate=sf.read(path,dtype='float32')
    assert rate==48000
    x=x[round(rate*start):round(rate*(start+3.4))]
    x.tofile(out/'input.f32')
    prefix=str(out/take)
    subprocess.run([exe,out/'input.f32',prefix],check=True)
    for hz in [12000,24000]:
        for look in [0,240,480]:
            y=np.fromfile(f'{prefix}{hz}-{look}.f32',dtype='float32')
            assert np.isfinite(y).all() and len(y)==len(x)
            diff=y-x
            amplitude=lambda d: round(float(20*np.log10(np.linalg.norm(d)/np.linalg.norm(x)+1.e-12)),2)
            if look==0:
                baseline=y
            spectrum=np.abs(np.fft.rfft(diff*np.hanning(len(diff))))**2
            hi=np.fft.rfftfreq(len(diff),1/rate)>=6000
            print(take,hz,look,'effect',amplitude(diff),'change',amplitude(y-baseline),
                  'above 6k',round(float(10*np.log10(spectrum[hi].sum()/spectrum.sum())),2))
            sf.write(f'{prefix}{hz}-{look}.wav',y,rate,subtype='FLOAT')
