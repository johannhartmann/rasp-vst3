"""Re-cut the quick comparison from the full comparison renders for the default source set."""

from pathlib import Path
import json
import sys
import numpy as np
import soundfile as sf
from render_physical import align, measure, RATE, TARGET

# start times in the montage, source id and section, current and new renderer
SECTIONS = [
    ((0, 12), "rise", 16.25, None, "phrase_auto", "tract"),
    ((24, 33), "freestyle", 0.44, 8.15, "phrase_rasp", "new_rasp"),
    ((42, 50), "scat", 3.05, 10.14, "phrase_growl", "new_growl"),
    ((58, 66), "rise", 19.94, None, "rattle_melodic", "new_rattle"),
    ((74, 98), "freestyle", 0.0, None, "cpp50", "new_rasp"),
    ((122, 150), "rise", 0.0, None, "cpp100", "new_growl"),
]


def make(root):
    out = np.zeros(RATE * 178)
    parts = []
    for starts, source, begin, end, key_a, key_b in SECTIONS:
        for at, key in zip(starts, [key_a, key_b]):
            x, rate = sf.read(root / source / (key + ".flac"))
            assert rate == RATE
            y = x[
                round(begin * RATE) : None if end is None else round(end * RATE)
            ].copy()
            ramp = np.sin(np.linspace(0, np.pi / 2, 384)) ** 2
            y[:384] *= ramp
            y[-384:] *= ramp[::-1]
            y, _ = align(y, TARGET)
            sl = slice(at * RATE, at * RATE + len(y))
            assert not np.any(out[sl])
            out[sl] = y
            parts.append(
                dict(
                    at=at,
                    source=source,
                    start=begin,
                    end=end,
                    renderer=key,
                    samples=len(y),
                )
            )
    p = root / "throat-riot-Phrase-AB.wav"
    sf.write(p, out, RATE, subtype="PCM_24")
    y, s = sf.read(p)
    assert s == RATE and np.max(np.abs(y - out)) < 2**-22
    for part in parts:
        pos = part["at"] * RATE
        l, tp = measure(y[pos : pos + part["samples"]])
        assert abs(l - TARGET) < 0.11 and tp < -1
        part.update(lufs=l, dbtp=tp)
        print(part)
    (root / "reel.json").write_text(json.dumps(parts, indent=2) + "\n")


if __name__ == "__main__":
    make(Path(sys.argv[1]))
