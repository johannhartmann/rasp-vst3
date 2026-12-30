"""Render and verify the CVT-informed experiment matrix on local human takes."""
import csv
from dataclasses import asdict
import hashlib
import html
import importlib.metadata
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

from cvt_experiments import Experiment,Settings,settings,track_pitch

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'build/cvt-experiments'
SOURCES=[
    ('ah','Bekanntes Ah','examples/input/ahh.wav','hy96, ahh.wav, CC0; vorhandener Projektvokal'),
    ('emvd_low','EMVD 2 · tiefe Phrase','research/references/emvd/Singer2_ClearVoice_Low_lyrics.wav','EMVD 1.0, Singer 2, ClearVoice / Low / lyrics, Autorenrang 2; CC BY 4.0'),
    ('emvd_high','EMVD 3 · hohe Phrase','research/references/emvd/Singer3_ClearVoice_High_lyrics.wav','EMVD 1.0, Singer 3, ClearVoice / High / lyrics, Autorenrang 2; CC BY 4.0'),
    ('female','Weibliche Gesangsphrase','research/references/clean_female_soft_melody.mp3','buggly, feminine singing gibberish soft melody, CC0; Handyaufnahme, Clean-Eignung noch hörend prüfen'),
]
START=['dry','rasp_2_50_protected','rasp_4_50_adaptive','growl_85_15','creak_16','rattle_24','combo_15']


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def db(x): return float(20*np.log10(max(float(x),1e-15)))
def true_peak(x): return db(np.max(abs(signal.resample_poly(x,4,1))))


def matched(x,target=-23.):
    meter=pyln.Meter(48000)
    gain=0.
    for _ in range(10):
        error=target-meter.integrated_loudness(x*10**(gain/20))
        if abs(error)<.01: break
        gain+=error
    y=x*10**(gain/20)
    if true_peak(y)>-1:
        raise ValueError('Not enough common-target true-peak headroom')
    return y,gain


def metrics(x,y,exp):
    delta=y-x
    conf=np.interp(np.arange(len(x))/2,np.arange(len(exp.conf)),exp.conf)
    quiet=conf<.02
    # Independent tracking of output; compare against the input on exactly the
    # same frame grid. This catches octave jumps but does not judge naturalness.
    _,_,ot=track_pitch(signal.resample_poly(y,1,2))
    it=exp.track
    assert len(ot['f0_hz'])==len(it['f0_hz'])
    source_good=it['confidence']>.85
    accepted=source_good&(ot['confidence']>.5)
    cents=1200*np.log2(ot['f0_hz'][accepted]/it['f0_hz'][accepted])
    agreement=np.count_nonzero(abs(cents)<50)/max(np.count_nonzero(source_good),1)
    return {'difference_rms_relative_db':db(np.linalg.norm(delta)/max(np.linalg.norm(x),1e-20)),
            'rejected_input_max_difference':float(np.max(abs(delta[quiet]))) if quiet.any() else None,
            'input_confident_frames':int(source_good.sum()),
            'output_tracking_coverage':float(accepted.sum()/max(source_good.sum(),1)),
            'tracker_agreement_within_50_cents':float(agreement),
            'tracker_abs_cents_p50_p95':np.percentile(abs(cents),[50,95]).tolist() if len(cents) else None,
            'raw_peak_dbfs':db(max(abs(y)))}


def legacy_ah(length):
    result={}
    for key,file,section in [('legacy_grain','research/listening/Rasp-Ah-Tiefenkorn.wav',1),
                             ('legacy_growl','examples/Rasp-0.1-vs-0.2.wav',3)]:
        x,sr=sf.read(ROOT/file,dtype='float64')
        assert sr==48000 and x.ndim==1
        offset=section*(length+round(.22*sr))
        result[key]=(x[offset:offset+length],{'path':file,'sha256':sha(ROOT/file),'offset_samples':offset})
        assert len(result[key][0])==length
    return result


def verify_effects(x,exp,renders):
    # Silence and independence are invariants, not perceptual claims.
    assert np.array_equal(renders['dry'],x)
    delta15=renders['growl_85_15']-x
    assert np.max(abs(renders['growl_85_30']-x-2*delta15))<1e-10
    assert np.max(abs((renders['combo_30']-renders['combo_15'])-delta15))<1e-10
    assert exp.identity_error<1e-7 and exp.max_lpc_pole<1.
    # Every active technique must actually change this real vocal take.
    for key in ['rasp_2_50_protected','growl_85_15','creak_16','rattle_24']:
        assert np.linalg.norm(renders[key]-x)>1e-5


def render():
    OUT.mkdir(parents=True,exist_ok=True)
    specs=settings(); records=[]; sources=[]
    silent=Experiment(np.zeros(48000))
    silent_renders=silent.render_all(specs)
    assert all(np.count_nonzero(y)==0 for y in silent_renders.values())
    print(f'All {len(specs)} settings preserve digital silence.',flush=True)
    for take,label,path,attribution in SOURCES:
        src=ROOT/path;original_hash=sha(src)
        x,sr=sf.read(src,dtype='float64',always_2d=True)
        assert sr==48000
        # All selected sources are mono; do not hide a stereo fold-down.
        assert x.shape[1]==1
        x=x[:,0]
        exp=Experiment(x,sr)
        outputs=exp.render_all(specs)
        verify_effects(x,exp,outputs)
        source={'id':take,'label':label,'path':path,'sha256':original_hash,'attribution':attribution,
                'sample_rate':sr,'frames':len(x),'duration_s':len(x)/sr,
                'f0_hz_p10_p50_p90':np.percentile(exp.f0[exp.conf>.6],[10,50,90]).tolist(),
                'input_confident_fraction':float(np.mean(exp.conf>.85)),
                'partial_envelope_bandwidth_hz':exp.bandwidth,'accent_times_s':exp.accent_times.tolist(),
                'gesture_envelope_bandwidth_hz':exp.gesture_bandwidth,
                'lpc_roundtrip_max_error':exp.identity_error,'maximum_lpc_pole':exp.max_lpc_pole}
        sources.append(source)
        print(take,'pitch range',np.round(source['f0_hz_p10_p50_p90'],1),'voiced',round(source['input_confident_fraction'],2),flush=True)
        folder=OUT/take;folder.mkdir(exist_ok=True)
        extra=legacy_ah(len(x)) if take=='ah' else {}
        source['legacy_sources']={k:v[1] for k,v in extra.items()}
        all_specs=specs+[Settings('legacy_grain','Historisch','Bisher bevorzugtes tiefes Korn'),Settings('legacy_growl','Historisch','VST3 0.2.0 · kräftiger Growl')] if extra else specs
        for k,v in extra.items(): outputs[k]=v[0]
        # One common target for all files; fail instead of hiding a limiter or
        # independently reducing a problematic example below the target.
        for spec in all_specs:
            y=outputs[spec.name]
            m=metrics(x,y,exp)
            pcm,gain=matched(y)
            file=folder/f'{spec.name}.wav'
            sf.write(file,pcm,sr,subtype='PCM_24')
            actual,arsr=sf.read(file,dtype='float64')
            assert arsr==sr and actual.shape==x.shape and np.isfinite(actual).all()
            assert np.max(abs(actual-pcm))<=2**-23+1e-12
            measured=float(pyln.Meter(sr).integrated_loudness(actual))
            peak=true_peak(actual)
            assert abs(measured+23)<.03 and peak<=-1
            # Quantized playback alignment compared with the same exported dry.
            rec={'take':take,**asdict(spec),'file':file.relative_to(OUT).as_posix(),
                 'gain_db':gain,'output_lufs':measured,'true_peak_4x_dbtp':peak,
                 'sha256':sha(file),**m}
            records.append(rec)
            print(take,spec.name,'pitch agreement',round(m['tracker_agreement_within_50_cents'],3),'delta',round(m['difference_rms_relative_db'],1),flush=True)
        # Short entry comparison; all takes full length, silence only between.
        parts=[];timeline=[];cursor=0
        for key in START:
            y,rs=sf.read(folder/f'{key}.wav',dtype='float64');assert rs==sr
            if parts: parts.append(np.zeros(round(.65*sr)));cursor+=round(.65*sr)
            timeline.append({'variant':key,'start_s':cursor/sr,'end_s':(cursor+len(y))/sr})
            parts.append(y);cursor+=len(y)
        montage=np.concatenate(parts)
        sf.write(folder/'Einstieg.wav',montage,sr,subtype='PCM_24')
        readback,_=sf.read(folder/'Einstieg.wav',dtype='float64');assert np.array_equal(readback,montage)
        source['entry_timeline']=timeline
        # Raw diagnostic traces and a compact pitch/gate plot.
        track=exp.track
        with (folder/'input_analysis.csv').open('w',newline='',encoding='utf-8') as fh:
            wr=csv.writer(fh);wr.writerow(['time_s','candidate_f0_hz','confidence','rms','valid'])
            wr.writerows(zip(*(track[k] for k in ['time_s','f0_hz','confidence','rms','valid'])))
        fig,axes=plt.subplots(3,1,figsize=(12,7),sharex=True,constrained_layout=True)
        axes[0].plot(np.arange(len(x))/sr,x,lw=.4);axes[0].set_ylabel('Original');axes[0].set_title(label+' · Analyse ausschließlich am menschlichen Eingang')
        axes[1].plot(track['time_s'],np.where(track['confidence']>.6,track['f0_hz'],np.nan),lw=1);axes[1].set_ylabel('f₀-Kandidat (Hz)')
        axes[2].plot(track['time_s'],track['confidence'],label='Stimmhaftigkeit')
        axes[2].plot(np.arange(len(exp.x))/24000,exp.gate(specs[1]),label='Effektfreigabe 15/40 ms',alpha=.7)
        axes[2].set_ylabel('0–1');axes[2].set_xlabel('Sekunden');axes[2].legend()
        fig.savefig(folder/'analysis.png',dpi=130);plt.close(fig)
        assert sha(src)==original_hash
    manifest={'target_lufs':-23,'format':'48 kHz mono PCM24','offline_only':True,
              'versions':{k:importlib.metadata.version(k) for k in ['numpy','scipy','soundfile','pyloudnorm']},
              'method_hashes':{p:sha(ROOT/'research'/p) for p in ['cvt_experiments.py','render_cvt_experiments.py']},
              'checks':{'all_settings_digital_silence':True,'raw_dry_bitidentical':True,'independent_controls_superpose':True,
                        'gain_only_matching':True,'originals_unchanged':True,'wav_exports_reread':True},
              'sources':sources,'renders':records,'note':'Tracker agreement is not a perceptual guarantee. Source labels and clean status follow metadata. Listening notes are separate and refer to specific renders.'}
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    with (OUT/'measurements.csv').open('w',newline='',encoding='utf-8') as fh:
        keys=['take','name','group','label','difference_rms_relative_db','tracker_agreement_within_50_cents','output_tracking_coverage','rejected_input_max_difference','output_lufs','true_peak_4x_dbtp']
        wr=csv.DictWriter(fh,fieldnames=keys,extrasaction='ignore');wr.writeheader();wr.writerows(records)
    write_page(manifest)
    print('Complete:',len(records),'renders;',len(sources),'human sources.',flush=True)


def write_page(manifest):
    data=json.dumps(manifest,ensure_ascii=False).replace('</','<\\/')
    page='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rasp · CVT-Versuchsreihe</title><style>
:root{color-scheme:dark}body{margin:0;background:#101722;color:#e5edf8;font:16px/1.6 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:28px}h1{font-size:clamp(28px,5vw,46px);line-height:1.15}h2{font-size:22px}p{max-width:85ch}.muted{color:#a7b6c8}a{color:#8ed9e0}section,details{background:#1b2737;border:1px solid #34455d;padding:22px;border-radius:14px;margin:22px 0}.row{display:flex;gap:14px;flex-wrap:wrap;align-items:center}.box{flex:1;min-width:260px}select,button,input{font:inherit;padding:10px;border:1px solid #526784;border-radius:7px;background:#23374c;color:#fff}select{max-width:100%;width:100%}button{cursor:pointer}button.active{background:#21656a;border-color:#86e2d9}audio{width:100%;margin:12px 0}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;border-bottom:1px solid #3d5069;text-align:left}.scroll{overflow:auto}summary{cursor:pointer;font-weight:650}label{display:block;margin:10px 0}img{max-width:100%;height:auto}.pill{display:inline-block;background:#29445b;border-radius:20px;padding:4px 12px}.note{border-left:3px solid #e7b76c;padding-left:16px}.ratings label{display:inline-block;margin-right:15px}.ratings input{width:46px}
</style><main><p class="muted">RASP / OFFLINE-VERSUCHSREIHE</p><h1>Rauigkeit hinzufügen.<br>Die melodische Stimme erhalten.</h1>
<p>Vier menschliche Ausgangstakes, getrennte Rasp- und Growl-Varianten sowie Creaking- und Rattle-Akzente. Alle Hördateien: −23 LUFS, 48 kHz Mono. Die Parameter sind Versuche, keine bestätigten Nachbildungen einer CVT-Stimmtechnik.</p>
<p class="note">Beurteile Melodie, Vokalfärbung, Konsonanten und Zusammengehörigkeit der Rauigkeit getrennt. Nach dem eigenen Vergleich kannst du das <a href="../../research/CVT_HOERPROTOKOLL.md">Hörprotokoll des Assistenten zur ersten Serie</a> lesen.</p>
<section><label for="take">1 · Ausgangstake</label><select id="take"></select><p id="sourceInfo" class="muted"></p>
<h2>2 · Gleiche Stelle vergleichen</h2><p>Beim Umschalten zwischen A und B bleibt die Position erhalten. Starte mit dem Original gegen eine einzelne Variante. „Neue verdeckte Paarung“ verbirgt die Namen bis zur Auflösung.</p>
<div class="row"><div class="box"><label for="a">A</label><select id="a"></select><audio id="audioA" controls preload="metadata"></audio></div><div class="box"><label for="b">B</label><select id="b"></select><audio id="audioB" controls preload="metadata"></audio></div></div>
<div class="row"><button id="playA">A hören</button><button id="playB">B hören</button><button id="stop">Pause</button><button id="blind">Neue verdeckte Paarung</button><button id="reveal">Namen aufdecken</button></div><p id="playing" aria-live="polite"></p>
<details><summary>Bewertung dieser Paarung speichern</summary><p>1 = schwach / schlecht, 5 = stark / gut. „Rauigkeit“ ist eine Stärkeangabe; die übrigen Felder beurteilen die Eignung.</p><div id="ratings" class="ratings"></div><label>Notiz / auffällige Zeitstelle<input id="note" style="width:90%" type="text"></label><button id="save">Bewertung lokal merken</button> <button id="export">Bewertungen als JSON exportieren</button><p id="saved" aria-live="polite"></p></details>
</section><section><h2>Kurze Einstiegsrunde</h2><p>Original → Rasp H4–H9 / 2 dB → Rasp mit tiefer Pegelbewegung / 4 dB → Growl 85 Hz / 0,15 → Creaking 0,16 → Rattle 0,24 → Rasp + Growl. Zwischen vollständigen Takes liegen 0,65 s Pause.</p><audio id="entry" controls preload="none"></audio><div id="timeline"></div></section>
<details><summary>Alle Varianten, Messungen und Eingangsdiagnose</summary><p>Tonhöhenübereinstimmung misst nur denselben automatischen Tracker gegenüber dem Eingang. Sie bestätigt keinen subjektiven Melodieerhalt. Historische Ah-Versionen haben bereits weitere Bearbeitungsschritte und sind entsprechend gekennzeichnet.</p><div class="scroll"><table><thead><tr><th>Variante</th><th>Änderung RMS</th><th>Tracker ±50 Cent</th><th>Hördatei</th></tr></thead><tbody id="all"></tbody></table></div><img id="analysis" alt="Tonhöhenschätzung und Effektfreigabe des Eingangs"></details>
<details><summary>Natürliche CVT-Referenzen</summary><p>Andere Darbietungen, keine gepaarten Zielaufnahmen. Nur als Stilreferenz vergleichen. Ebenfalls −23 LUFS.</p><div id="references"></div></details>
<p><a href="manifest.json">Parameter, Herkunft und Prüfsummen</a> · <a href="measurements.csv">Messwerte</a> · <a href="../../research/CVT_EXPERIMENTS.md">Methoden und Grenzen</a> · <a href="../cvt-analysis/index.html">CVT-Analyse</a></p></main>
<script>const data=DATA;
const $=id=>document.getElementById(id);let current=null,hidden=false,pair={},scores=[];
try{scores=JSON.parse(localStorage.getItem('rasp-cvt-scores-v1')||'[]')}catch(e){}
const shortlist=['dry','rasp_2_50_protected','rasp_4_50_adaptive','rasp_2_90_protected','growl_85_15','growl_follow_15','creak_16','rattle_24','combo_15'];
data.sources.forEach(s=>$('take').add(new Option(s.label,s.id)));
function renderRows(){return data.renders.filter(r=>r.take===$('take').value)}
function optionLabel(r){return r.label+(r.tracker_agreement_within_50_cents<.95?' · ⚠ Trackerabweichung':'')}
function restoreChoices(a,b){['a','b'].forEach(k=>{$(k).replaceChildren();const groups={};renderRows().forEach(r=>{if(!groups[r.group]){groups[r.group]=document.createElement('optgroup');groups[r.group].label=r.group;$(k).append(groups[r.group])}groups[r.group].append(new Option(optionLabel(r),r.name))});$(k).disabled=false});$('a').value=a;$('b').value=b}
function setFiles(){['a','b'].forEach(k=>{pair[k]=renderRows().find(r=>r.name===$(k).value);const au=$(k==='a'?'audioA':'audioB');au.src=pair[k].file;au.load()});hidden=false;$('a').disabled=$('b').disabled=false;$('playing').textContent=''}
function loadTake(){document.querySelectorAll('audio').forEach(x=>x.pause());current=null;const s=data.sources.find(s=>s.id===$('take').value);$('sourceInfo').textContent=s.attribution+' · '+s.duration_s.toFixed(2)+' s';['a','b'].forEach(k=>{$(k).replaceChildren();const groups={};renderRows().forEach(r=>{if(!groups[r.group]){groups[r.group]=document.createElement('optgroup');groups[r.group].label=r.group;$(k).append(groups[r.group])}groups[r.group].append(new Option(optionLabel(r),r.name))})});$('a').value='dry';$('b').value='rasp_2_50_protected';setFiles();$('entry').src=s.id+'/Einstieg.wav';$('analysis').src=s.id+'/analysis.png';$('timeline').textContent=s.entry_timeline.map(t=>t.start_s.toFixed(2)+' s: '+renderRows().find(r=>r.name===t.variant).label).join(' · ');$('all').replaceChildren();renderRows().forEach(r=>{const tr=document.createElement('tr');[r.label,r.difference_rms_relative_db<-200?'unverändert':r.difference_rms_relative_db.toFixed(1)+' dB',(100*r.tracker_agreement_within_50_cents).toFixed(1)+' %'].forEach(v=>{const td=document.createElement('td');td.textContent=v;tr.append(td)});const td=document.createElement('td'),a=document.createElement('a');a.href=r.file;a.textContent='WAV';td.append(a);tr.append(td);$('all').append(tr)})}
function play(k){const next=$(k==='a'?'audioA':'audioB');const pos=current?current.currentTime:next.currentTime;document.querySelectorAll('audio').forEach(a=>{if(a!==next)a.pause()});next.currentTime=Math.min(pos,Number.isFinite(next.duration)?Math.max(0,next.duration-.01):pos);next.play().catch(e=>{$('playing').textContent='Wiedergabe bitte direkt am Player starten.'});current=next;$('playing').textContent=k.toUpperCase()+': '+(hidden?'verdeckt':pair[k].label)}
['a','b'].forEach(k=>$(k).addEventListener('change',()=>{document.querySelectorAll('audio').forEach(a=>a.pause());setFiles();current=null}));
$('take').onchange=loadTake;$('playA').onclick=()=>play('a');$('playB').onclick=()=>play('b');$('stop').onclick=()=>document.querySelectorAll('audio').forEach(a=>a.pause());
$('blind').onclick=()=>{document.querySelectorAll('audio').forEach(a=>a.pause());const choices=shortlist.filter(k=>renderRows().some(r=>r.name===k));let a=choices[Math.floor(Math.random()*choices.length)],b=a;while(a===b)b=choices[Math.floor(Math.random()*choices.length)];restoreChoices(a,b);setFiles();hidden=true;current=null;['a','b'].forEach(k=>{$(k).replaceChildren(new Option('Verdeckt '+k.toUpperCase(),pair[k].name));$(k).disabled=true});$('playing').textContent='Neue verdeckte Paarung bereit.'};
$('reveal').onclick=()=>{hidden=false;restoreChoices(pair.a.name,pair.b.name);$('playing').textContent='A: '+pair.a.label+' | B: '+pair.b.label};
['A','B'].forEach(k=>{const d=document.createElement('div');const title=document.createElement('b');title.textContent=k+' ';d.append(title);['Melodie','Zusammengehörigkeit','Konsonanten','Rauigkeit'].forEach(metric=>{const l=document.createElement('label');l.textContent=metric+' ';const input=document.createElement('input');input.type='number';input.min=1;input.max=5;input.value=3;input.id='score_'+k+'_'+metric;l.append(input);d.append(l)});$('ratings').append(d)});
$('save').onclick=()=>{const r={time:new Date().toISOString(),take:$('take').value,a:pair.a.name,b:pair.b.name,blind:hidden,note:$('note').value,scores:{}};document.querySelectorAll('#ratings input').forEach(x=>r.scores[x.id]=Number(x.value));scores.push(r);try{localStorage.setItem('rasp-cvt-scores-v1',JSON.stringify(scores));$('saved').textContent='Bewertung lokal gespeichert.'}catch(e){$('saved').textContent='Im Arbeitsspeicher gespeichert; bitte jetzt JSON exportieren.'}};
$('export').onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(scores,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='rasp-cvt-bewertungen.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)};
['A_Creaking','B_Distortion','C_Rattle','D_Growl'].forEach(k=>['M','F'].forEach(v=>{const label=document.createElement('p');label.textContent=k.replace('_',' ')+' · '+v;const a=document.createElement('audio');a.controls=true;a.preload='none';a.src='../cvt-comparison/'+k+'_'+v+'.wav';$('references').append(label,a)}));
document.querySelectorAll('audio').forEach(a=>a.addEventListener('play',()=>{document.querySelectorAll('audio').forEach(b=>{if(a!==b)b.pause()});if(a===$('audioA')||a===$('audioB'))current=a}));loadTake();
</script></html>'''
    (OUT/'index.html').write_text(page.replace('DATA',data),encoding='utf-8')


if __name__=='__main__': render()
