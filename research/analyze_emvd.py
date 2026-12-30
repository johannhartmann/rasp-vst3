"""Measure supplied EMVD references and build an equal-loudness listening set.

No voice synthesis, pitch shifting, denoising or plug-in processing is applied.
Run with the packages listed in requirements-analysis.txt.
"""
from argparse import ArgumentParser
import csv
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "research" / "references"
RATE = 48000
PAIRS = [(2, "Low"), (2, "Mid"), (3, "Low"), (3, "Mid")]


def db(value):
    return float(20 * np.log10(max(float(value), 1e-12)))


def periodicity(x, rate):
    """ACF candidates, not an asserted sung pitch, especially for growl."""
    x = signal.resample_poly(x, 8000, rate)
    x = signal.sosfilt(signal.butter(4, [50, 1500], fs=8000, btype="bandpass", output="sos"), x)
    size, hop = 640, 80  # 80 ms windows, 10 ms hop
    estimates, strengths, alternatives = [], [], []
    for pos in range(0, len(x) - size + 1, hop):
        frame = x[pos:pos + size]
        frame = frame - np.mean(frame)
        if np.mean(frame * frame) < 1e-10:
            continue
        corr = signal.correlate(frame, frame, mode="full", method="fft")[size - 1:]
        cumulative = np.r_[0, np.cumsum(frame * frame)]
        lags = np.arange(11, 161)
        denom = np.sqrt(cumulative[size - lags] * (cumulative[size] - cumulative[lags]))
        scores = corr[lags] / np.maximum(denom, 1e-20)
        peaks, _ = signal.find_peaks(scores)
        if not len(peaks):
            continue
        best_score = float(np.max(scores[peaks]))
        eligible = peaks[scores[peaks] >= max(0.3, 0.9 * best_score)]
        if not len(eligible):
            continue
        chosen = eligible[0]
        estimates.append(8000 / lags[chosen])
        strengths.append(float(scores[chosen]))
        alternatives.append([round(8000 / lags[p], 1) for p in sorted(peaks, key=lambda p: -scores[p])[:3]])
    if not estimates:
        return {"candidate_hz_p10_p50_p90": None, "median_normalized_acf": None, "frames": 0}
    return {"candidate_hz_p10_p50_p90": np.percentile(estimates, [10, 50, 90]).round(2).tolist(),
            "median_normalized_acf": round(float(np.median(strengths)), 4),
            "frames": len(estimates), "example_top_candidates_hz": alternatives[len(alternatives) // 2]}


def measure(meta):
    path = REF / "emvd" / meta["file_name"]
    data, rate = sf.read(path, dtype="float64", always_2d=True)
    info = sf.info(path)
    if not np.all(np.isfinite(data)):
        raise ValueError(f"Non-finite samples: {path}")
    mono = data.mean(axis=1)
    duration = len(mono) / rate
    # All selected vowels last approximately 5 seconds; use their central 3 s.
    length = min(3.0, duration - 0.2)
    start = int(round((duration - length) * 0.5 * rate))
    excerpt = mono[start:start + round(length * rate)].copy()
    # Tiny edge fades affect only the separate audition excerpts.
    nfade = round(0.005 * rate)
    fade = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, nfade))
    excerpt[:nfade] *= fade
    excerpt[-nfade:] *= fade[::-1]
    if rate != RATE:
        gcd = math.gcd(rate, RATE)
        excerpt = signal.resample_poly(excerpt, RATE // gcd, rate // gcd)
    peak = float(np.max(np.abs(data)))
    rms = float(np.sqrt(np.mean(data * data)))
    f, p = signal.welch(excerpt, RATE, nperseg=8192, noverlap=4096)
    total = max(float(p[(f >= 20) & (f < 20000)].sum()), 1e-20)
    bands = {}
    for lo, hi in [(20, 250), (250, 1000), (1000, 4000), (4000, 12000), (12000, 20000)]:
        bands[f"{lo}-{hi}_hz_percent"] = round(100 * float(p[(f >= lo) & (f < hi)].sum()) / total, 3)
    result = {
        **meta, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "sample_rate": rate, "channels": data.shape[1], "subtype": info.subtype,
        "duration_s": round(duration, 6), "peak_dbfs": round(db(peak), 3),
        "rms_dbfs": round(db(rms), 3), "crest_db": round(db(peak / max(rms, 1e-20)), 3),
        "dc_offset": float(np.mean(mono)), "samples_abs_ge_0_999": int(np.count_nonzero(np.abs(data) >= 0.999)),
        "source_lufs": float(pyln.Meter(rate).integrated_loudness(data)),
        "excerpt_start_s": start / rate, "excerpt_length_s": len(excerpt) / RATE,
        "excerpt_lufs_before_gain": float(pyln.Meter(RATE).integrated_loudness(excerpt)),
        "excerpt_bands": bands, "periodicity": periodicity(excerpt, RATE),
    }
    return result, excerpt


def plot_pair(out, label, rows, clips):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.grid": False})
    fig, axes = plt.subplots(3, 2, figsize=(13, 9), constrained_layout=True)
    for column, (row, x) in enumerate(zip(rows, clips)):
        title = "Clean" if row["name"] == "ClearVoice" else "Death Growl"
        axes[0, column].plot(np.arange(len(x))[::48] / RATE, x[::48], color="#2075a8", linewidth=0.6)
        axes[0, column].set(title=f"{title} | {row['audition_lufs']:.1f} LUFS", xlim=(0, 3), ylim=(-0.5, 0.5), ylabel="Amplitude")
        f, t, z = signal.stft(x, RATE, nperseg=4096, noverlap=3584)
        zdb = 20 * np.log10(np.maximum(np.abs(z), 1e-8))
        axes[1, column].pcolormesh(t, f, zdb, shading="auto", cmap="magma", vmin=-90, vmax=-25)
        axes[1, column].set(ylim=(0, 5000), xlim=(0, 3), ylabel="Hz", xlabel="Excerpt seconds")
        f, p = signal.welch(x, RATE, nperseg=16384)
        axes[2, column].semilogx(f[1:], 10 * np.log10(np.maximum(p[1:], 1e-15)), color="#2075a8")
        axes[2, column].set(xlim=(40, 10000), ylim=(-130, -30), ylabel="PSD (dBFS/Hz)", xlabel="Hz")
        axes[2, column].grid(alpha=0.2)
    fig.suptitle(f"EMVD {label} | vowel a | same display scales\nEqual-loudness excerpts; independent takes, no pitch matching", fontsize=14)
    fig.savefig(out / f"{label}_analysis.png", dpi=140)
    plt.close(fig)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "emvd-analysis")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(out / ".matplotlib"))
    with (REF / "emvd_metadata_files.csv").open(encoding="utf-8-sig", newline="") as stream:
        metadata = {r["file_name"]: r for r in csv.DictReader(stream)}
    rows, excerpts = [], []
    for singer, register in PAIRS:
        for technique in ("ClearVoice", "DeathGrowl"):
            name = f"Singer{singer}_{technique}_{register}_a.wav"
            meta = metadata[name]
            assert meta["authors_rank"] == "2"
            row, excerpt = measure(meta)
            rows.append(row)
            excerpts.append(excerpt)
            print(f"Measured {name}: peak {row['peak_dbfs']:.1f} dBFS, {row['source_lufs']:.1f} LUFS", flush=True)
    # Common comfortable target; constant gain only, no limiter/compressor.
    target = -23.0
    true_peaks = [db(np.max(np.abs(signal.resample_poly(x, 4, 1)))) + target - r["excerpt_lufs_before_gain"]
                  for r, x in zip(rows, excerpts)]
    target -= max(0.0, max(true_peaks) + 1.0)
    for row, x in zip(rows, excerpts):
        row["gain_db"] = target - row["excerpt_lufs_before_gain"]
        x *= 10 ** (row["gain_db"] / 20)
        row["audition_lufs"] = float(pyln.Meter(RATE).integrated_loudness(x))
        row["audition_true_peak_4x_dbtp"] = db(np.max(np.abs(signal.resample_poly(x, 4, 1))))
        assert abs(row["audition_lufs"] - target) < 0.05
        assert row["audition_true_peak_4x_dbtp"] <= -0.999
    overview, timeline = [], []
    cursor = 0
    gap = np.zeros(round(0.35 * RATE))
    pair_gap = np.zeros(round(0.8 * RATE))
    for i, (singer, register) in enumerate(PAIRS):
        label = f"{i + 1:02d}_Singer{singer}_{register}"
        clips = excerpts[2 * i:2 * i + 2]
        pair_rows = rows[2 * i:2 * i + 2]
        pair = np.concatenate([clips[0], gap, clips[1]])
        sf.write(out / f"{label}_clean-growl.wav", pair, RATE, subtype="PCM_24")
        for j, (row, clip) in enumerate(zip(pair_rows, clips)):
            if j:
                overview.append(gap)
                cursor += len(gap)
            timeline.append(dict(start_s=cursor / RATE, end_s=(cursor + len(clip)) / RATE,
                                 file=row["file_name"], source_start_s=row["excerpt_start_s"], gain_db=row["gain_db"]))
            overview.append(clip)
            cursor += len(clip)
        if i < len(PAIRS) - 1:
            overview.append(pair_gap)
            cursor += len(pair_gap)
        plot_pair(out, label, pair_rows, clips)
    sf.write(out / "00_EMVD_Clean-Growl_4-Paare.wav", np.concatenate(overview), RATE, subtype="PCM_24")
    report = dict(source="User-provided EMVD 1.0", source_doi="10.5281/zenodo.8406322",
                  archive_md5="179f9d3aca33d1f4fb6b3d3c47192e73", target_lufs=target,
                  audition_status="Not heard by assistant: audio input unavailable in this session",
                  method="Central 3 s, 5 ms fades, mono mean, resample_poly only if needed; static gain, no limiting/pitch change",
                  periodicity_warning="ACF repeat rates are candidates, not proof of melody pitch, subharmonic ratio or physiology",
                  versions={p: importlib.metadata.version(p) for p in ("numpy", "scipy", "soundfile", "pyloudnorm", "matplotlib")},
                  rows=rows, timeline=timeline)
    (out / "analysis.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    with (out / "timeline.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=timeline[0].keys())
        writer.writeheader()
        writer.writerows(timeline)
    lines = ["# EMVD: erster Clean-/Growl-Vergleich", "",
             f"Alle acht 3-s-Ausschnitte: {target:.2f} LUFS, ausschließlich konstanter Gain. 48 kHz mono / PCM24.",
             "Der Assistent konnte die Audioeingabe dieser Sitzung nicht hören; dies ist eine Messauswertung und Hörvorbereitung.", "",
             "[Gesamtvergleich](00_EMVD_Clean-Growl_4-Paare.wav)", "",
             "| Start | Ende | Originaldatei | Original ab | Gain |", "| --- | --- | --- | --- | --- |"]
    for t in timeline:
        lines.append(f"| {t['start_s']:.2f} s | {t['end_s']:.2f} s | {t['file']} | {t['source_start_s']:.3f} s | {t['gain_db']:.2f} dB |")
    lines += ["", "## Messwerte der Originale", "", "| Datei | Peak dBFS | RMS dBFS | LUFS | Samples ≥ 0,999 | ACF-Kandidat Hz (Median) | ACF-Stärke |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        per = r['periodicity']
        lines.append(f"| {r['file_name']} | {r['peak_dbfs']:.2f} | {r['rms_dbfs']:.2f} | {r['source_lufs']:.2f} | {r['samples_abs_ge_0_999']} | {per['candidate_hz_p10_p50_p90'][1]} | {per['median_normalized_acf']} |")
    lines += ["", "ACF-Kandidat = dominante Wiederholungsrate in 80-ms-Fenstern nach Bandbegrenzung auf 50–1500 Hz. Bei rauer Stimme kann der Wert einer Unterperiode folgen; er belegt keine Melodietonhöhe. Clippingzählung schließt Verzerrung vor der Digitalisierung nicht aus.", "",
              "## Vergleichsgrafiken", ""]
    for i, (singer, register) in enumerate(PAIRS):
        label = f"{i + 1:02d}_Singer{singer}_{register}"
        lines.append(f"![{label}]({label}_analysis.png)")
    lines += ["", "## Herkunft", "", "Modan Tailleur, Julien Pinquier, Laurent Millot, Corsin Vogel und Mathieu Lagrange: Extreme Metal Vocals Dataset (EMVD), Version 1.0, DOI 10.5281/zenodo.8406322, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Vom Nutzer bereitgestelltes Archiv. Änderungen der Hörkopien: Ausschnitt, 5-ms-Randblenden, gegebenenfalls Mono/Sampleratenkonvertierung, konstanter Pegelabgleich. Original-WAVs unverändert. Keine Empfehlung oder Billigung durch die Urheber impliziert.", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")
    # Decode the written files: validate format, length and quantized level match.
    for wav in out.glob("*.wav"):
        y, sr = sf.read(wav)
        assert sr == RATE and np.all(np.isfinite(y)) and np.max(np.abs(y)) < 1
    decoded, _ = sf.read(out / "00_EMVD_Clean-Growl_4-Paare.wav")
    assert len(decoded) == cursor
    for t in timeline:
        x = decoded[round(t['start_s'] * RATE):round(t['end_s'] * RATE)]
        assert abs(pyln.Meter(RATE).integrated_loudness(x) - target) < 0.05
    print(f"Verified 4 pairs; overview {cursor / RATE:.2f} s; target {target:.2f} LUFS", flush=True)


if __name__ == "__main__":
    main()
