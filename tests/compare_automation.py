"""Compare two Whisky and Cigars builds under the same six-parameter ride as the ASIO probe."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import numpy as np


def compare(host, before, after, source):
    n = source.stat().st_size // 4
    if n < 64 or n*4 != source.stat().st_size:
        raise ValueError('Expected a nonempty mono Float32 file at 48 kHz')
    report = dict(samples=n, input_sha256=sha256(source.read_bytes()).hexdigest())
    with TemporaryDirectory() as work:
        events = Path(work)/'ride'
        with events.open('w', encoding='ascii') as f:
            for j, frame in enumerate(range(0,n,64)):
                amount = (j%101)/100
                for index,value in enumerate((amount,1-amount,amount,.9,(j//41)%2,.75),1):
                    f.write(f'{frame} {index} {value}\n')
        results = []
        for name,bundle in (('before',before),('after',after)):
            path = Path(work)/name
            subprocess.run([host,bundle,source,path,'48000','-64',events,'-'],check=True)
            meta = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
            module = Path(meta.pop('path')).resolve()
            if not module.is_relative_to(bundle.resolve()):
                raise ValueError('Host loaded an unexpected module')
            report[name] = dict(version=meta.pop('version'),sha256=sha256(module.read_bytes()).hexdigest())
            # The Auto display name was translated in 0.9.5. Its VST3 ID,
            # range, step count and default must still match.
            auto=meta['parameters'][6]
            if auto['id']==6 and auto['name'].lower().startswith('auto'):
                auto['name']='Auto'
            if name=='before':
                contract = meta
            if (contract!=meta or meta['layout']!=[1,1] or meta['rate']!=48000 or
                    meta['latency']!=96 or meta['offline'] or meta['mixed']):
                raise ValueError('Unexpected processing setup or changed host contract')
            # The native host appends enough silence to return the delayed tail.
            samples = np.fromfile(path,dtype='<f4')[meta['latency']:]
            if len(samples)!=n or not np.isfinite(samples).all() or not samples.any():
                raise ValueError('Bad render')
            results.append(samples)
        # Compare in double precision so subnormal Float32 differences remain visible.
        delta = np.abs(results[0].astype(np.float64)-results[1].astype(np.float64))
        report.update(changed=int(np.count_nonzero(delta)),max_abs=float(delta.max()),
                      changed_above_1e_36=int(np.count_nonzero(delta>1e-36)))
        print(json.dumps(report,indent=2))
        if report['changed_above_1e_36']:
            raise SystemExit('Differences exceed filter underflow residues')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('host','before','after','source'):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    compare(**vars(args))
