"""Create level-matched local listening examples from verified motion renders."""
import json
import html
import numpy as np
import soundfile as sf
from render_vocal_motion import OUT, SR, PRESETS, TARGET, TAKES, sha, true_peak
from motion_accents import render as accents

NAMES = dict(dry='Original', rasp='Rasp', growl='Growl', blend='Rasp + Growl',
             creak='Creaking', rattle='Rattle')
CUTS = dict(emvd_high=(9.85,3.55), mid11=(0,4.7), mid20=(0,4.4),
            ah=(0,2.49), female=(3.3,3.3), emvd_low=(10.9,3.))


def compare():
    accents()
    records = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))['records']
    assert len(records)==len(TAKES)*len(PRESETS)
    assert all(sha(OUT/r['file'])==r['sha256'] for r in records)
    labels = {row[0]:row[1] for row in TAKES}
    montage = []
    for take,start in [('emvd_high',9.65),('mid11',.05),('mid20',.05)]:
        for variant in ['dry','akzente']:
            y, sr = sf.read(OUT/take/(variant+'.wav'),start=round(start*SR),frames=round(4.5*SR))
            assert sr==SR and len(y)==round(4.5*SR)
            y[:480] *= np.linspace(0,1,480)
            fade = 5760 if take=='mid20' else 1440
            y[-fade:] *= np.linspace(1,0,fade)
            montage.extend([y,np.zeros(SR//2)])
    demo = np.concatenate(montage)
    assert true_peak(demo)<-1.
    sf.write(OUT/'Vorher-Nachher.wav',demo,SR,subtype='PCM_24')
    lines = [f"""<!DOCTYPE html><html lang="de"><meta charset="utf-8">
<title>Rasp · Zweite Hörserie</title><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{{margin:4vw auto;max-width:950px;padding:0 20px;font:17px/1.5 system-ui;background:#101b22;color:#e3edef}}
section{{margin:2em 0;border-top:1px solid #496069}}h2,a{{color:#8fddc9}}
div{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:18px}}
audio{{display:block;width:100%;margin:.5em 0}}small{{color:#adc4cd}}</style>
<h1>Rasp und melodischer Growl</h1>
<h2>Meine Auswahl · gezielte Akzente</h2>
<p>Jeweils erst trocken, dann mit von Hand gesetzten Reglerfahrten. Die Stimme wechselt nach zehn Sekunden.</p>
<small>0 s · EMVD High &nbsp; 10 s · EMVD 11 &nbsp; 20 s · EMVD 20</small>
<audio controls preload="metadata" src="Vorher-Nachher.wav"></audio>
<p>Sechs echte Stimmen · {TARGET:g} LUFS pro Gesamtaufnahme · 48 kHz mono.
Die kurzen Vergleiche spielen Original, Rasp, Growl und Kombination im selben Abstand.
Die Einzelplayer enthalten die vollständigen Aufnahmen.</p>
<p><a href="../../research/VOCAL_MOTION.md">Hörprotokoll</a> ·
<a href="manifest.json">Quellen, Regler und Messwerte</a></p>"""]
    for take,(start,length) in CUTS.items():
        clips = []
        lines.append(f'<section><h2>{html.escape(labels[take])}</h2>')
        lines.append(f'<label>Ganze Aufnahme · gezielte Akzente<audio controls preload="none" src="{take}/akzente.wav"></audio></label>')
        step = length+.45
        times = ' · '.join(f'{i*step:g} s {NAMES[k]}' for i,k in enumerate(list(NAMES)[:4]))
        lines.append(f'<small>{times}</small><audio controls preload="none" src="{take}/Vergleich.wav"></audio><div>')
        for name,label in NAMES.items():
            path = OUT/take/(name+'.wav')
            lines.append(f'<label>{label}<audio controls preload="none" src="{take}/{name}.wav"></audio></label>')
            if name in ('creak','rattle'):
                continue
            y,sr = sf.read(path,start=round(start*SR),frames=round(length*SR))
            assert sr==SR and len(y)==round(length*SR)
            ramp = np.linspace(0,1,240)
            y[:240] *= ramp
            y[-240:] *= ramp[::-1]
            clips += [y,np.zeros(round(.45*SR))]
        sf.write(OUT/take/'Vergleich.wav',np.concatenate(clips[:-1]),SR,subtype='PCM_24')
        lines.append('</div></section>')
    lines.append("""<script>document.addEventListener('play',e=>{
    for(const a of document.querySelectorAll('audio')) if(a!==e.target)a.pause()
    },true)</script></html>""")
    (OUT/'index.html').write_text('\n'.join(lines),encoding='utf8')


if __name__ == '__main__':
    compare()
