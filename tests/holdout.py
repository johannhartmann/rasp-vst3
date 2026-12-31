"""More human takes, with blinded full-length A/B, clean anchors and pitch checks.

Run from the repository root with research requirements installed. All generated
audio and answer keys stay under build/. No reference media is required in CI.
"""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

import check_vst as vst
from listen_page import SETTINGS, create_page
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'research'))
from reference_analysis import track_pitch
from phrase_motion import PhrasedVoice
from rattle_motion import render as rattle

RATE = 48000
METER = pyln.Meter(RATE)
NEW = [(9,'Low'), (14,'Mid'), (22,'High')]


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(file):
    x, rate = sf.read(file)
    if rate!=RATE or x.ndim!=1 or not np.isfinite(x).all():
        raise ValueError(f'Expected finite mono 48 kHz singing in {file}')
    return x


def level(x):
    return float(METER.integrated_loudness(x))


def peak(x):
    return float(20*np.log10(np.max(np.abs(signal.resample_poly(x,4,1)))))


def normalize(x, target):
    y = x.copy()
    for _ in range(10):
        change = target-level(y)
        if abs(change)<.01:
            break
        y *= 10**(change/20)
    return y


def tracks(x):
    return track_pitch(signal.resample_poly(x,1,2))[2]


def compare(source, result):
    voiced = source['valid'] & (source['confidence']>.85)
    paired = voiced & result['valid'] & (result['confidence']>.5)
    cents = 1200*np.log2(result['f0_hz']/source['f0_hz'])
    errors = np.flatnonzero(paired & (abs(cents)>50))
    ranges = []
    if len(errors):
        for run in np.split(errors,np.flatnonzero(np.diff(errors)>1)+1):
            worst = run[np.argmax(abs(cents[run]))]
            ranges.append(dict(start=round(float(source['time_s'][run[0]]),3),
                               end=round(float(source['time_s'][run[-1]])+.008,3),
                               cents=round(float(cents[worst]),1)))
    return dict(voiced=int(voiced.sum()),paired=int(paired.sum()),over50=len(errors),
                lost=int(voiced.sum()-paired.sum()),spots=ranges)


def examples(held_only):
    for singer, register in NEW:
        src = Path('research/references/emvd') / f'Singer{singer}_ClearVoice_{register}_lyrics.wav'
        x = read(src)
        voice = PhrasedVoice(x)
        layers = voice.layers()
        ref = {k:x+depth*layers[k] for k,depth in
               dict(rasp=.94,growl=.90,creak=.73,auto=1.).items()}
        ref.update(rattle(x,voice.weights['rattle'][::48],voice.conf))
        yield register.lower()+str(singer),src,normalize(x,-26),ref,'EMVD 1.0, CC BY 4.0'
        del voice,layers,ref
    if held_only:
        return
    root = Path('build/phrase-motion')
    manifest = json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    rows = [r for r in manifest['records'] if r['variant']=='dry']
    if len(rows)!=9:
        raise ValueError('Nine original takes expected')
    for row in rows:
        path = root / row['file']
        if sha(path)!=row['sha256']:
            raise ValueError(f'Changed dry take {path}')
        yield row['take'],path,read(path),{k:read(path.with_name(k+'.wav')) for k in SETTINGS},row['credit']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('host',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--held-only',action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    host_digest = sha(args.host)
    vst.HOST = args.host.resolve()
    for name,file,x,refs,credit in examples(args.held_only):
        print(name,file,flush=True)
        dest = args.out / name
        dest.mkdir()
        source = tracks(x)
        meta = dict(source=str(file),sha256=sha(file),settings=SETTINGS,credit=credit,
                    seconds=len(x)/RATE,host_sha256=host_digest)
        sounds = {'dry':x}
        for effect,values in SETTINGS.items():
            wet,_,data = vst.native(args.bundle.resolve(),x,RATE,127,
                                    [(0,i+1,value) for i,value in enumerate(values)])
            if not np.isfinite(wet).all() or wet.shape!=x.shape or np.array_equal(x.astype('float32'),wet):
                raise ValueError(f'{name} {effect} invalid render')
            meta['module_sha256'] = sha(Path(data['path']))
            answer = secrets.choice('AB')
            sounds[effect+'-'+answer] = wet.astype(float)
            sounds[effect+('-A' if answer=='B' else '-B')] = refs[effect]
            stats = compare(source,tracks(wet))
            delta = 20*np.log10(np.linalg.norm(x-wet)/np.linalg.norm(x))
            meta[effect] = dict(plugin=answer,delta_db=round(float(delta),2),pitch=stats)
            print(effect,stats['voiced'],stats['lost'],stats['over50'],round(delta,1),flush=True)
        # One common target across the clean anchor and all twelve variants.
        target = min(-26.,min(level(y)-peak(y)-1.3 for y in sounds.values()))
        meta['target_lufs'] = target
        meta['files'] = {}
        for tag,y in sounds.items():
            out = dest/(tag+'.wav')
            sf.write(out,normalize(y,target),RATE,subtype='PCM_24')
            copy = read(out)
            loud,top = level(copy),peak(copy)
            if not (abs(loud-target)<.05 and top<=-1 and copy.shape==x.shape):
                raise ValueError(f'Check levels {out} {loud} {top} expected {target}')
            meta['files'][tag] = dict(lufs=loud,peak_4x_db=top,sha256=sha(out))
        (dest/'key.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    create_page(args.out)


if __name__=='__main__':
    main()
