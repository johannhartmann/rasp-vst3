"""Windows VST3 editor lifecycle test. No visible window or live DAW is needed."""
import os
from pathlib import Path
import sys
import numpy as np
import check_vst as vst

bundle, vst.HOST = [Path(p).resolve() for p in sys.argv[1:]]
signal = vst.vowel(48000, 240)
for state in (None, vst.LEGACY):
    os.environ.pop('WHISKY_AND_CIGARS_EDITOR_TEST',None)
    dry, before, _ = vst.native(bundle,signal,48000,64,[],state)
    os.environ['WHISKY_AND_CIGARS_EDITOR_TEST']='1'
    wet, after, _ = vst.native(bundle,signal,48000,64,[],state)
    assert np.array_equal(dry,wet) and before==after
