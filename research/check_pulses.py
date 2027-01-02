"""Regression checks and plots for the offline pulse experiments."""

from pathlib import Path
import sys
import numpy as np
from matplotlib import pyplot as plt
from pulse_lab import compare, pulses, valve, RATE


def harmonics(t, e, n):
    start, end = t["bounds"][n : n + 2]
    frame = e[start:end]
    return np.fft.rfft(frame)[:6] / len(frame)


def check(probe, out):
    # Analytic diagnostic only. This is never included in the listening trials.
    time = np.arange(2 * 48000) / 48000
    hz = 160 + np.clip(time - 1, 0, 1) * 145
    phase = np.cumsum(hz) * 2 * np.pi / 48000
    x = 0.2 * np.sin(phase) + 0.1 * np.cos(phase * 2) + 0.04 * np.sin(phase * 5)
    z, _, t = compare(probe, x, 0)
    for name in ["depth", "shape", "static", "moving", "return", "grouped"]:
        np.testing.assert_array_equal(z[name], z["neutral"])
    y, meta, t = compare(probe, x, 55)
    assert meta["full_db"] < -95
    for name in ["shape", "depth", "moving", "static"]:
        assert np.isfinite(y[name]).all() and np.max(abs(y[name] - x)) > 0.01
    fixed = valve(t, 0.279, 0)
    np.testing.assert_array_equal(fixed[1], np.full_like(fixed[1], 0.279))
    np.testing.assert_array_equal(fixed[2], t["static"])
    assert np.std(t["gap"][RATE // 2 : RATE]) > 0.001
    assert (t["gap"] >= 0.035).all() and (t["moving"] <= 1).all()
    silent = {
        k: np.zeros_like(t[k]) for k in ["source", "gate", "strain", "pitch", "cycle"]
    }
    assert not valve(silent, 0.28, 1.15)[0].any()
    assert not pulses(silent)[0].any()
    pulse = t["source"].astype(float)
    shaped = pulse + meta["shape"]["gain"] * t["shape_delta"]
    scaled = pulse + meta["depth"]["gain"] * t["depth_delta"]
    bounds = t["bounds"]
    centers = ((bounds[:-1] + bounds[1:]) // 2) * 2
    valid = (centers > 12000) & (centers < len(hz)) & (abs(t["sequence"]) > 0.05)
    ids = np.where(valid)[0]
    assert len(ids) > 150
    cents = 1200 * np.log2(RATE / np.diff(bounds)[ids] / hz[centers[ids]])
    assert np.median(abs(cents)) < 30
    err = max(abs(harmonics(t, shaped - pulse, i)[1]) for i in ids)
    assert err < 1e-8
    print(
        "Cycles, median absolute cents, maximum H1 delta",
        len(ids),
        np.median(abs(cents)),
        err,
    )
    fig, axes = plt.subplots(2, 2, figsize=(11, 6), layout="constrained")
    for row, pick in enumerate([ids[20], ids[-20]]):
        start, end = bounds[pick : pick + 2]
        for arm, signal in [("neutral", pulse), ("depth", scaled), ("shape", shaped)]:
            axes[row, 0].plot(signal[start:end], label=arm)
            h = abs(harmonics(t, signal, pick))[1:]
            axes[row, 1].plot(np.arange(1, 6), 20 * np.log10(h + 1e-12), "o-")
        axes[row, 0].set(
            xlabel="Cycle sample at 24 kHz",
            ylabel="Excitation",
            title=["Steady", "Glide"][row],
        )
        axes[row, 1].set(xlabel="Harmonic", ylabel="dB")
    axes[0, 0].legend()
    fig.savefig(out)


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
