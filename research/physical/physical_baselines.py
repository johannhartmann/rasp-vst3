"""Reproduce the 4d936c8 Rasp core and offline renders before loudness matching.

Requires NumPy, SciPy, a C++17 compiler and a local checkout of throat-riot.
Pass a trusted checkout. Its Python sources and C++ header are executed.
"""

import ctypes
from functools import lru_cache
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

_WRAPPER = r"""
#include "ThroatRiotDSP.h"
extern "C" void process_take(const double* x, double* y, int n, float amount) {
    ThroatRiotDSP dsp;
    dsp.prepare(48000);
    const int delay = dsp.latencySamples();
    for (int i = 0; i < n + delay; ++i) {
        const float input = i < n ? static_cast<float>(x[i]) : 0.f;
        const float output = dsp.process(input, amount);
        if (i >= delay) y[i - delay] = output;
    }
}
"""


@lru_cache(maxsize=4)
def _compile(header):
    """Keep the loaded code in memory and discard all temporary build files."""
    with tempfile.TemporaryDirectory(prefix="throat-riot-baseline-") as directory:
        temp = Path(directory)
        (temp / "ThroatRiotDSP.h").write_bytes(header)
        (temp / "process.cpp").write_text(_WRAPPER, encoding="utf-8")
        subprocess.run(
            [
                os.environ.get("CXX", "g++"),
                "-std=c++17",
                "-O2",
                "-shared",
                "-fPIC",
                "process.cpp",
                "-o",
                "core.so",
            ],
            cwd=temp,
            check=True,
        )
        process = ctypes.CDLL(str(temp / "core.so")).process_take
        vector = np.ctypeslib.ndpointer(np.float64, ndim=1, flags="C_CONTIGUOUS")
        process.argtypes = [vector, vector, ctypes.c_int, ctypes.c_float]
        process.restype = None
        return process


def _without(header, term):
    """Zero exactly one term in a temporary variant of the pinned core."""
    if header.count(term) != 1:
        raise ValueError(f"Expected one occurrence of {term!r} in ThroatRiotDSP.h")
    return header.replace(term, b"0.f")


@lru_cache(maxsize=2)
def _offline(research):
    """Load the selected checkout's script-style imports without changing sys.path."""
    names = ("cvt_experiments", "vocal_motion", "phrase_motion", "rattle_motion")
    saved = {k: sys.modules.get(k) for k in names}
    old_flag = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        for name in names:
            path = research / (name + ".py")
            spec = importlib.util.spec_from_file_location(name, path)
            script = importlib.util.module_from_spec(spec)
            sys.modules[name] = script
            spec.loader.exec_module(script)
        return (
            sys.modules["phrase_motion"].PhrasedVoice,
            sys.modules["rattle_motion"].render,
        )
    finally:
        sys.dont_write_bytecode = old_flag
        for name, old in saved.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


def baselines(x, root):
    """Return seven baselines and three diagnostics as raw, aligned 48 kHz mono float64."""
    x = np.ascontiguousarray(x, dtype=np.float64)
    if x.ndim != 1 or len(x) < 24000 or not np.isfinite(x).all():
        raise ValueError("Expected finite 48 kHz mono samples, at least 0.5 seconds")
    root = Path(root).resolve()
    source = root / "src" / "ThroatRiotDSP.h"
    if not source.exists():
        source = root / "src" / "RaspDSP.h"
    header = source.read_bytes().replace(b"RaspDSP", b"ThroatRiotDSP")
    no_shift = _without(header, b"maxShift * timing")
    no_pulse = _without(header, b"1.15f * drive * secondary")
    single = _without(no_pulse, b"0.22f * alternating * halfRate")
    PhrasedVoice, render_rattle = _offline(root / "research")
    result = {}
    for name, amount, variant in (
        ("cpp50", 0.50, header),
        ("cpp100", 1.0, header),
        ("cpp_no_shift", 0.50, no_shift),
        ("cpp_no_pulse", 1.0, no_pulse),
        ("cpp_single", 1.0, single),
    ):
        process = _compile(variant)
        y = np.empty_like(x)
        process(x, y, len(x), amount)
        result[name] = y

    voice = PhrasedVoice(x)
    layers = voice.layers()
    # research/render_phrase_motion.py DEPTHS, applied after internal trims.
    for key, depth in (("rasp", 0.94), ("growl", 0.90), ("auto", 1.0), ("creak", 0.73)):
        result["phrase_" + key] = x + depth * layers[key]

    # render_rattle.py reads the fourth effect control from controls.csv.
    # Reproduce the 1 ms sampling and %.5f precision of that round trip.
    values = voice.weights["rattle"][::48]
    control = np.fromiter((float("%.5f" % a) for a in values), float, count=len(values))
    result["rattle_melodic"] = render_rattle(x, control, voice.conf)["melodisch"]
    if any(y.shape != x.shape or not np.isfinite(y).all() for y in result.values()):
        raise RuntimeError("Baseline failed shape or finiteness checks")
    return result
