"""Verify existing blind trials against a freshly built VST3 without reassigning A/B."""
import argparse
import io
import json
from pathlib import Path
import numpy as np
import soundfile as sf

from listen_page import trial_keys
from holdout import NEW, RATE, SETTINGS, normalize, read, sha, vst


def check(args):
    vst.HOST=args.host.resolve()
    keys=sorted(args.trials.glob('*/key.json'))
    held={register.lower()+str(singer) for singer,register in NEW}
    if len(keys)!=12 or not held.issubset({k.parent.name for k in keys}):
        raise ValueError('Expected all twelve trial sets')
    result={'version':vst.VERSION,'host_sha256':sha(vst.HOST),'verified':{}}
    for key in keys:
        name=key.parent.name
        meta=json.loads(key.read_text(encoding='utf-8'))
        file=Path(meta['source'])
        names=trial_keys(meta)
        if sha(file)!=meta['sha256']:
            raise ValueError(f'Source or settings changed: {name}')
        x=read(file)
        if name in held:
            x=normalize(x,-26.)
        for tag,item in meta['files'].items():
            if sha(key.with_name(tag+'.wav'))!=item['sha256']:
                raise ValueError(f'Trial changed: {name}/{tag}')
        checked={}
        for effect,values in SETTINGS.items():
            wet,_,data=vst.native(args.bundle.resolve(),x,RATE,127,
                                  [(0,i+1,value) for i,value in enumerate(values)])
            digest=sha(Path(data['path']))
            if digest!=result.setdefault('module_sha256',digest):
                raise ValueError('Plugin changed while testing')
            original=names[effect]
            tag=original+'-'+meta[original]['plugin']
            expected=read(key.with_name(tag+'.wav'))
            # 0.9.2 used -26 LUFS for all twelve sets. Avoid rounding the
            # post-quantization measurement back into a normalization target.
            target=meta.get('target_lufs',-26.)
            buf=io.BytesIO()
            sf.write(buf,normalize(wet.astype(float),target),RATE,format='WAV',subtype='PCM_24')
            buf.seek(0)
            actual,_=sf.read(buf)
            if not np.array_equal(expected,actual):
                raise ValueError(f'Different PCM for {name}/{effect}: {np.max(abs(expected-actual))}')
            checked[effect]=meta['files'][tag]['sha256']
        result['verified'][name]=checked
        print(name,len(checked),'matched',flush=True)
    with args.report.open('x',encoding='utf-8') as out:
        json.dump(result,out,indent=2)
    print(result['module_sha256'],sum(map(len,result['verified'].values())),'matches')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('bundle','host','trials','report'):
        parser.add_argument(name,type=Path)
    check(parser.parse_args())
