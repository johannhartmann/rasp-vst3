"""Prepare loudness-matched full CVT recordings supplied by the user.

No network access. No trimming, fades, mono fold-down, resampling, dynamics,
pitch processing or synthesis. Only constant gain and gaps between files.
"""
import csv
import hashlib
import html
import importlib.metadata
import json
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "research/references/cvt"
OUT = ROOT / "build/cvt-comparison"
TECHNIQUES = [
    ("A", "Creaking", 240, "https://cvtresearch.com/description-and-sound-of-creak-creaking/"),
    ("B", "Distortion", 219, "https://cvtresearch.com/effects/distortion/"),
    ("C", "Rattle", 245, "https://cvtresearch.com/description-and-sound-of-rattle/"),
    ("D", "Growl", 255, "https://cvtresearch.com/description-and-sound-of-growl/"),
]


def db(value):
    return float(20 * np.log10(max(float(value), 1e-12)))


def true_peak(x):
    return db(np.max(np.abs(signal.resample_poly(x, 4, 1, axis=0))))


def write_and_check(path, data, rate):
    sf.write(path, data, rate, subtype="PCM_24")
    decoded, actual_rate = sf.read(path, dtype="float64", always_2d=True)
    assert actual_rate == rate and decoded.shape == data.shape
    assert np.all(np.isfinite(decoded)) and np.max(np.abs(decoded)) < 1
    assert np.max(np.abs(decoded - data)) <= 2 ** -23 + 1e-12
    return decoded


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows, raw = [], {}
    for label, technique, number, page in TECHNIQUES:
        for voice in ("M", "F"):
            path = SOURCE / f"CVT+{voice}+{number}.mp3"
            data, rate = sf.read(path, dtype="float64", always_2d=True)
            assert np.all(np.isfinite(data)) and len(data) / rate > 0.4
            measured = float(pyln.Meter(rate).integrated_loudness(data))
            assert np.isfinite(measured)
            key = f"{label}_{technique}_{voice}"
            raw[key] = data
            rows.append(dict(key=key, label=label, technique=technique, cvt_number=number,
                             voice=voice, file=path.name, source_page=page,
                             source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                             source_bytes=path.stat().st_size, sample_rate=rate,
                             channels=data.shape[1], frames=len(data), duration_s=len(data) / rate,
                             source_lufs=measured, source_peak_dbfs=db(np.max(np.abs(data))),
                             source_true_peak_4x_dbtp=true_peak(data),
                             samples_abs_ge_0_999=int(np.count_nonzero(np.abs(data) >= 0.999))))
    # Refuse to alter the format implicitly if a different set is supplied.
    assert len({(r['sample_rate'], r['channels']) for r in rows}) == 1
    rate, channels = rows[0]['sample_rate'], rows[0]['channels']
    target = -23.0
    worst_peak = max(r['source_true_peak_4x_dbtp'] + target - r['source_lufs'] for r in rows)
    target -= max(0.0, worst_peak + 1.0)
    matched = {}
    for row in rows:
        gain = target - row['source_lufs']
        # Absolute/relative loudness gates can change at the new level.
        # Re-measure to refine a single constant gain, never dynamics processing.
        for _ in range(8):
            data = raw[row['key']] * 10 ** (gain / 20)
            measured = float(pyln.Meter(rate).integrated_loudness(data))
            if abs(measured - target) < 0.005:
                break
            gain += target - measured
        else:
            raise ValueError(f"Loudness matching did not converge: {row['file']}")
        row['gain_db'] = gain
        row['output_file'] = f"{row['key']}.wav"
        y = write_and_check(OUT / row['output_file'], data, rate)
        row['output_lufs'] = float(pyln.Meter(rate).integrated_loudness(y))
        row['output_true_peak_4x_dbtp'] = true_peak(y)
        assert abs(row['output_lufs'] - target) < 0.05
        assert row['output_true_peak_4x_dbtp'] <= -0.999
        matched[row['key']] = y
        print(f"{row['key']}: {row['duration_s']:.3f}s | {row['source_lufs']:.2f} -> {row['output_lufs']:.2f} LUFS | {gain:+.2f} dB", flush=True)
    timelines = {}
    gap = np.zeros((round(rate * 0.8), channels))

    def sequence(name, selected):
        parts, timeline, cursor = [], [], 0
        for i, row in enumerate(selected):
            if i:
                parts.append(gap)
                cursor += len(gap)
            data = matched[row['key']]
            parts.append(data)
            timeline.append(dict(key=row['key'], start_s=cursor / rate,
                                 end_s=(cursor + len(data)) / rate,
                                 start_frame=cursor, frames=len(data)))
            cursor += len(data)
        y = write_and_check(OUT / name, np.concatenate(parts), rate)
        for item, row in zip(timeline, selected):
            segment = y[item['start_frame']:item['start_frame'] + item['frames']]
            assert np.array_equal(segment, matched[row['key']])
            assert abs(pyln.Meter(rate).integrated_loudness(segment) - target) < 0.05
        timelines[name] = timeline

    for voice in ('M', 'F'):
        sequence(f"CVT_{voice}_A-bis-D.wav", [r for r in rows if r['voice'] == voice])
    for label, technique, number, page in TECHNIQUES:
        sequence(f"{label}_{technique}_M-dann-F.wav", [r for r in rows if r['label'] == label])
    sequence("CVT_Alle_A-bis-D_M-dann-F.wav", rows)
    for row in rows:
        assert hashlib.sha256((SOURCE / row['file']).read_bytes()).hexdigest() == row['source_sha256']
    manifest = dict(target_lufs=target, method="Full decoded recordings, static gain only, original stereo/sample rate, 0.8 s gaps",
                    source="Complete Vocal Institute / CVT Research, user-supplied local MP3 files",
                    listening_status="No assistant listening verdict; audio input unavailable in this session",
                    versions={p: importlib.metadata.version(p) for p in ('numpy', 'scipy', 'soundfile', 'pyloudnorm')},
                    rows=rows, timelines=timelines)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    # Provenance and reproducible gains stay with the incoming files, without media bytes.
    (SOURCE / "comparison_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    with (OUT / "timeline.csv").open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['comparison', 'key', 'start_s', 'end_s', 'start_frame', 'frames'])
        writer.writeheader()
        for name, items in timelines.items():
            writer.writerows(dict(comparison=name, **item) for item in items)
    md = ["# CVT: pegelangepasster Vergleich", "",
          f"Acht vollständige Aufnahmen, jeweils {target:.2f} LUFS. {rate} Hz, {channels} Kanäle, PCM24.",
          "Konstanter Gain; keine Schnitte, Tonhöhenänderung, Kompression oder Entrauschung. 0,8 s Pause zwischen Beispielen.", "",
          "[Hörseite mit acht Playern](index.html) · [Männlich A–D](CVT_M_A-bis-D.wav) · [Weiblich A–D](CVT_F_A-bis-D.wav)", "",
          "| Technik | M beginnt | F beginnt | M Länge | F Länge |", "| --- | --- | --- | --- | --- |"]
    for i, (label, technique, _, _) in enumerate(TECHNIQUES):
        m, f = [r for r in rows if r['label'] == label]
        md.append(f"| {label} {technique} | {timelines['CVT_M_A-bis-D.wav'][i]['start_s']:.3f} s | {timelines['CVT_F_A-bis-D.wav'][i]['start_s']:.3f} s | {m['duration_s']:.3f} s | {f['duration_s']:.3f} s |")
    md += ["", "| Datei | Eingangs-LUFS | Gain dB | Ausgangs-LUFS | True Peak 4× dBTP |", "| --- | --- | --- | --- | --- |"]
    for row in rows:
        md.append(f"| {row['file']} | {row['source_lufs']:.2f} | {row['gain_db']:+.2f} | {row['output_lufs']:.2f} | {row['output_true_peak_4x_dbtp']:.2f} |")
    md += ["", "Die Kategorien stammen von den CVT-Quellseiten und Dateinummern. Keine eigene Hörklassifizierung des Assistenten. Eventuelle Einleitungen bleiben enthalten; es wurde nichts aufgrund unbestätigter Inhaltsannahmen entfernt. Die Dateien sind unterschiedliche Darbietungen, keine kontrollierten Vorher-/Nachher-Paare. Gleiche integrierte LUFS ersetzen keine subjektive Lautheitsbeurteilung einzelner Silben.", "",
           "Quelle: Complete Vocal Institute / CVT Research. Audiodateien vom Nutzer lokal bereitgestellt. Original-MP3s unverändert; abgeleitete WAVs nur dekodiert und im Pegel angepasst. Keine CC0-Freigabe behauptet. Quelle, SHA-256, Gain und Versionen: manifest.json. Alle Exporte erneut eingelesen; Dateiformat, Samplezahl, Quantisierung, Ausgangspegel, Abschnittsidentität und unveränderte Originale geprüft.", ""]
    (OUT / "README.md").write_text('\n'.join(md), encoding='utf-8')
    cards = []
    for label, technique, number, page in TECHNIQUES:
        players = []
        for row in [r for r in rows if r['label'] == label]:
            voice = 'Männlich' if row['voice'] == 'M' else 'Weiblich'
            players.append(f'<div class="voice"><b>{voice}</b><span>{row["duration_s"]:.1f} s · #{number}</span><audio controls preload="metadata" src="{row["output_file"]}"></audio></div>')
        cards.append(f'<section><h2><span class="letter">{label}</span>{html.escape(technique)}</h2>{"".join(players)}<a href="{label}_{technique}_M-dann-F.wav">Männlich → weiblich am Stück</a> · <a href="{page}">Quelle</a></section>')
    page = '''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CVT · Melodie mit Rauigkeit</title><style>
*{box-sizing:border-box}body{margin:0;background:#111922;color:#eaf1f7;font:17px/1.5 system-ui,sans-serif}main{max-width:1080px;margin:auto;padding:40px 24px}h1{font-size:clamp(28px,5vw,46px);line-height:1.12;margin:12px 0}h2{display:flex;gap:12px;align-items:center;font-size:23px;margin:0 0 20px}.eyebrow{color:#8ed6bf;letter-spacing:.13em;font-size:13px;font-weight:700}.lede{color:#b6c8d6;max-width:780px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px;margin:30px 0}section,.runs{background:#1b2835;padding:24px;border:1px solid #334455;border-radius:16px}.letter{background:#8ed6bf;color:#112820;border-radius:8px;padding:2px 12px}.voice{margin:18px 0}.voice span{float:right;color:#b6c8d6;font-size:14px}audio{display:block;width:100%;margin:8px 0 18px}a{color:#9edfd0}small,footer{color:#b6c8d6}.runs .grid{margin:10px 0 0}.runs h2{margin-bottom:8px}footer{margin-top:24px;font-size:14px}a:focus-visible{outline:2px solid #8ed6bf;outline-offset:3px}
</style><main><div class="eyebrow">RASP · REFERENZRUNDE 02</div><h1>Melodie mit Rauigkeit</h1><p class="lede">Welche Textur passt zur Stimme, während die Melodie klar bleibt? Vier Techniken, jeweils ein männliches und ein weibliches Beispiel. Vollständige Aufnahmen bei gemeinsam TARGET LUFS.</p>
<div class="grid">CARDS</div><div class="runs"><h2>Alle vier Techniken nacheinander</h2><small>A Creaking · B Distortion · C Rattle · D Growl</small><div class="grid"><div><b>Männlich</b><audio controls preload="metadata" src="CVT_M_A-bis-D.wav"></audio></div><div><b>Weiblich</b><audio controls preload="metadata" src="CVT_F_A-bis-D.wav"></audio></div></div></div>
<p>Beim Hören: Bleibt die Melodie deutlich? Passt die Art der Rauigkeit? Soll sie als kurzer Akzent oder durchgehend hörbar sein?</p><footer>Quelle: Complete Vocal Institute / CVT Research. Vom Nutzer bereitgestellte Aufnahmen. Konstanter Pegelabgleich, vollständige Dauer und Stereo erhalten. Unterschiedliche Darbietungen; Kategorien laut Quelle, kein eigenes Hörurteil des Assistenten. <a href="README.md">Pegel und Zeitmarken</a></footer></main>
<script>const players=[...document.querySelectorAll('audio')];players.forEach(p=>p.addEventListener('play',()=>players.forEach(q=>{if(q!==p)q.pause()})));</script></html>'''
    (OUT / 'index.html').write_text(page.replace('TARGET', f'{target:.1f}').replace('CARDS', ''.join(cards)), encoding='utf-8')
    print(f"Verified 8 originals, 8 matched WAVs and 7 sequences; common target {target:.2f} LUFS", flush=True)


if __name__ == '__main__':
    main()
