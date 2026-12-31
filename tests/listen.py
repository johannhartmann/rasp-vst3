"""Local-only comparisons on the human takes from research/phrase_motion."""
import hashlib
import json
from pathlib import Path
import secrets
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import resample_poly
import check_vst as vst
from listen_page import SETTINGS as controls, create_page

bundle = Path(sys.argv[1]).resolve()
vst.HOST = Path(sys.argv[2]).resolve()
root = Path('build/listen')
root.mkdir(parents=True, exist_ok=True)
meter = pyln.Meter(48000)


def match(signals):
    adjusted = [x*10**((-26-meter.integrated_loudness(x))/20) for x in signals]
    peak = max(np.max(abs(resample_poly(x,4,1))) for x in adjusted)
    return [x*min(1.,.88/peak) for x in adjusted]


sources = sorted(Path('build/phrase-motion').glob('*/dry.wav'))
if not sources:
    sys.exit('No local phrase-motion vocals found. Listening check outstanding.')
for p in sources:
    name = p.parent.name
    dry, rate = sf.read(p, dtype='float32')
    assert rate == 48000 and dry.ndim == 1
    dest = root/name
    dest.mkdir(exist_ok=True)
    meta = dict(source=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), settings=controls)
    print(name, flush=True)
    for k,v in controls.items():
        ref = sf.read(p.with_name(k+'.wav'))[0]
        wet = vst.render(bundle,dry,rate,0,127,v)
        assert np.isfinite(wet).all()
        pair = [ref,wet]
        order = secrets.randbelow(2)
        a,b = match(pair[::1-2*order])
        for tag,x in zip('AB',[a,b]):
            sf.write(dest/(k+'-'+tag+'.wav'),x,rate,subtype='PCM_24')
        meta[k] = dict(plugin='AB'[1-order],
                       delta_db=round(float(20*np.log10(np.linalg.norm(wet-dry)/np.linalg.norm(dry))),2))
    (dest/'key.json').write_text(json.dumps(meta,indent=2))
create_page(root)
