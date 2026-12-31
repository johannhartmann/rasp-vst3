"""Calibrate on the nine offline renders only, then score blinded VST3 renders.

These are descriptive ranges for listening triage. The three held-out takes
must not contribute to calibration. All input audio stays on this computer.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy import signal
from listen_page import trial_keys
from holdout import SETTINGS, read, tracks, sha


class VoicedSpectrum:
    def __init__(self,x):
        self.x=x
        tr=tracks(x)
        f=tr['f0_hz']
        valid=tr['valid'] & (tr['confidence']>.85) & (f>80) & (f<700)
        # 80 ms Hann windows every 32 ms. Exclude pitch transitions which
        # would smear harmonics into the frequency bands of the modulation.
        centres=[]
        pitches=[]
        for i in range(5,len(f)-5,4):
            region=slice(i-4,i+5)
            if np.all(valid[region]) and np.ptp(f[region])/f[i]<.045:
                centres.append(round(tr['time_s'][i]*24000))
                pitches.append(np.median(f[region]))
        if len(centres)<3:
            raise ValueError('Insufficient stable vocal frames')
        self.centres=np.asarray(centres)
        self.window=np.hanning(1920)
        self.bins=np.fft.rfftfreq(4096,1/24000)
        self.bins=self.bins[self.bins<=2800]
        pitch=np.asarray(pitches)[:,None]
        harmonic=np.rint(self.bins/pitch)
        offset=abs(self.bins-harmonic*pitch)
        self.carrier=(harmonic>=1)&(offset<=18)
        self.motion=(harmonic>=1)&(offset>=32)&(offset<=95)
        self.dry=self.spectrum(x)
        self.energy=np.sum(self.dry[self.carrier])
        self.power=np.dot(x,x)

    def spectrum(self,x):
        mono=signal.resample_poly(x,1,2)
        frames=mono[self.centres[:,None]+np.arange(-960,960)]
        return abs(np.fft.rfft(frames*self.window,4096,axis=1)[:,:len(self.bins)])**2

    def score(self,y):
        # Remove a constant gain before measuring added sidebands. That
        # prevents mere loudness matching from creating a positive result.
        residual=y-self.x*(np.dot(y,self.x)/self.power)
        def db(part):
            return round(float(10*np.log10(max(part/self.energy,1.e-15))),3)
        return {'partials_db':db(self.spectrum(y)[self.carrier].sum()),
                'sidebands_db':db(self.spectrum(residual)[self.motion].sum()),
                'stable_frames':len(self.centres)}


def calibrate(out):
    base=Path('build/phrase-motion')
    names=['ah','emvd_high','emvd_low','female','high8','high18','high24','mid11','mid20']
    voices={}
    for name in names:
        dry=base/name/'dry.wav'
        analyzer=VoicedSpectrum(read(dry))
        voices[name]={}
        for effect in SETTINGS:
            ref=dry.with_name(effect+'.wav')
            stats=analyzer.score(read(ref))
            voices[name][effect]=dict(**stats,ref_sha256=sha(ref),dry_sha256=sha(dry))
    ranges={}
    for effect in SETTINGS:
        ranges[effect]={}
        for field in ('partials_db','sidebands_db'):
            # Preserve the measured extrema. Never widen them based on
            # plugin results. Exceeding an extremum is a review flag.
            samples=[v[effect][field] for v in voices.values()]
            ranges[effect][field]=[min(samples),max(samples)]
    with out.open('x',encoding='utf-8') as file:
        json.dump({'ranges':ranges,'reference':voices},file,indent=2)
    print(json.dumps(ranges))


def compare(calibration,folder):
    calibration=json.loads(calibration.read_text(encoding='utf-8'))
    limits=calibration['ranges']
    report={}
    module=None
    totals={k:dict(voiced=0,lost=0,over50=0) for k in SETTINGS}
    for name,effects in calibration['reference'].items():
        base=Path('build/phrase-motion')/name
        dry=sha(base/'dry.wav')
        for label in SETTINGS:
            row=effects[label]
            if dry!=row['dry_sha256'] or sha(base/(label+'.wav'))!=row['ref_sha256']:
                raise ValueError(f'Changed calibration source {name}/{label}')
    for key in sorted(folder.glob('*/key.json')):
        meta=json.loads(key.read_text(encoding='utf-8'))
        if module is None:
            module=meta['module_sha256']
        names=trial_keys(meta)
        expected={'dry'} | {k+'-'+side for k in names.values() for side in 'AB'}
        if module!=meta['module_sha256']:
            raise ValueError(f'Inconsistent module or settings in {key}')
        if set(meta['files'])!=expected:
            raise ValueError(f'Incomplete listening set {key}')
        for tag,item in meta['files'].items():
            path=key.with_name(tag+'.wav')
            if item['sha256']!=sha(path):
                raise ValueError(f'Changed render {path}')
        analyzer=VoicedSpectrum(read(key.with_name('dry.wav')))
        voice=report[key.parent.name]={}
        for effect in SETTINGS:
            original=names[effect]
            tag=original+'-'+meta[original]['plugin']
            wet=key.with_name(tag+'.wav')
            for field in totals[effect]:
                totals[effect][field]+=meta[original]['pitch'][field]
            result=analyzer.score(read(wet))
            flags=[field for field,(lo,hi) in limits[effect].items() if not lo<=result[field]<=hi]
            voice[effect]=dict(**result,review=flags)
            if flags:
                print(key.parent.name,effect,flags,result)
    if not report:
        raise ValueError('No listening sets')
    (folder/'voice_metrics.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(module,totals)
    print(len(report),'takes',len(report)*len(SETTINGS),'renders')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('calibration',type=Path)
    parser.add_argument('--compare',type=Path)
    args=parser.parse_args()
    if args.compare:
        compare(args.calibration,args.compare)
    else:
        calibrate(args.calibration)
