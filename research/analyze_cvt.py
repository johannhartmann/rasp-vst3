"""Offline acoustic diagnostics of user-supplied CVT examples.

No audio is synthesized or changed. Repetition estimates are NOT sung pitches.
Run with requirements-analysis.txt; outputs go to build/cvt-analysis.
"""
import csv
import hashlib
import html
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'research/references/cvt'
OUT = ROOT / 'build/cvt-analysis'
FS = 16000
N = 1280  # 80 ms
HOP = 160  # 10 ms

# Windows selected from the full spectrogram, not auditory annotation. Ranges
# constrain a candidate harmonic carrier; they are not verified sung pitches.
WINDOWS = {
    'A_Creaking_M': [(2.30, 2.55, 210, 260), (6.00, 6.25, 180, 240)],
    'A_Creaking_F': [(1.00, 1.25, 290, 350)],
    'B_Distortion_M': [(.60, .85, 340, 390), (1.60, 1.85, 340, 390)],
    'B_Distortion_F': [(1.50, 1.75, 490, 570)],
    'C_Rattle_M': [(1.70, 1.95, 300, 370), (3.10, 3.35, None, None)],
    'C_Rattle_F': [(1.10, 1.35, 450, 510), (3.00, 3.25, None, None)],
    'D_Growl_M': [(.75, 1.00, 240, 290), (1.95, 2.20, 240, 300)],
    'D_Growl_F': [(1.80, 2.05, 380, 450)],
}


def spectrum(x):
    z = (x-x.mean())*signal.windows.hann(len(x),sym=False)
    p = abs(np.fft.rfft(z, n=65536))**2
    return np.fft.rfftfreq(65536,1/FS), p


def comb_mask(f, carrier, divisor=1):
    # Equal fixed bandwidth avoids rewarding a different candidate bandwidth.
    numbers = np.arange(1, int(4000*divisor/carrier)+1)
    if divisor > 1:
        numbers = numbers[numbers % divisor != 0]
    centers = numbers*carrier/divisor
    return np.any(abs(f[:,None]-centers[None,:])<=12., axis=1)


def local_windows(x, row):
    results = []
    for wi, (start, end, lower, upper) in enumerate(WINDOWS[row['key']]):
        seg = x[round(start*FS):round(end*FS)]
        f, power = spectrum(seg)
        band = (f>=80)&(f<=4000)
        fb, pb = f[band],power[band]
        # Choose best power concentration on a harmonic comb inside an explicit
        # manually selected range. Multiple grids can explain a rough spectrum.
        carrier = None
        hp = None
        if lower is not None:
            candidates = np.arange(lower,upper+.01,.25)
            values = [pb[comb_mask(fb,c)].sum() for c in candidates]
            carrier = float(candidates[int(np.argmax(values))])
            harmonic = comb_mask(fb,carrier)
            hp = float(pb[harmonic].sum())
        ratios = {}
        if carrier is not None:
            for divisor in [2,3]:
                mask = comb_mask(fb,carrier,divisor)&~harmonic
                ratios[f'grid_{divisor}_extra_to_carrier_db'] = float(10*np.log10(max(pb[mask].sum(),1e-20)/max(hp,1e-20)))
        # Sensitivity to frequency motion: refit a carrier in every 80 ms frame,
        # using +/-25 Hz masks to include the wider Hann mainlobe. These values
        # do not separate noise from vibrato, consonants, or codec artifacts.
        adaptive = []
        if carrier is not None:
            ff = np.fft.rfftfreq(8192,1/FS)
            bb = (ff>=80)&(ff<=4000)
            ff=ff[bb]
            cc=np.arange(lower,upper+.01,.5)
            nearest=np.rint(ff[None,:]/cc[:,None])
            masks=((nearest>=1)&(abs(ff[None,:]-nearest*cc[:,None])<=25)).astype(float)
            for pos in range(0,len(seg)-N+1,HOP):
                a=seg[pos:pos+N]; a=(a-a.mean())*signal.windows.hann(N,sym=False)
                pp=abs(np.fft.rfft(a,n=8192))[bb]**2
                scores=masks@pp
                best=int(np.argmax(scores))
                adaptive.append((float(cc[best]),float(scores[best]/max(pp.sum(),1e-20))))
        # Highest peaks at explicitly long lags; not a supraglottic estimate.
        lags, ac = acf(seg)
        peaks,_=signal.find_peaks(ac)
        slow = [i for i in peaks if 40<=FS/lags[i]<=160]
        slow.sort(key=lambda i:-ac[i])
        slow_peaks = [{'hz':float(FS/lags[i]),'acf':float(ac[i])} for i in slow[:3]]
        peaks,props=signal.find_peaks(10*np.log10(np.maximum(power,1e-20)),prominence=6.)
        peaks=[i for i in peaks if 50<=f[i]<=1800]
        peaks.sort(key=lambda i:-power[i])
        # Envelope modulation is measured in broad bands with a Hilbert
        # envelope. Harmonic beating can also create peaks: no tissue inference.
        envs = []
        for lo,hi in [(300,1200),(1200,4000)]:
            bx=signal.sosfiltfilt(signal.butter(4,[lo,hi],fs=FS,btype='bandpass',output='sos'),x)
            env=abs(signal.hilbert(bx))[round(start*FS):round(end*FS)]
            ef,ep=spectrum(env)
            eb=(ef>=20)&(ef<=150)
            emod=signal.sosfiltfilt(signal.butter(3,[20,150],fs=FS,btype='bandpass',output='sos'),abs(signal.hilbert(bx)))
            emod=emod[round(start*FS):round(end*FS)]
            peak_hz=float(ef[eb][np.argmax(ep[eb])])
            envs.append({'band_hz':[lo,hi],'peak_20_150_hz':peak_hz,
                         'peak_near_search_boundary': bool(peak_hz<25 or peak_hz>145),
                         'modulation_rms_over_mean':float(np.sqrt(np.mean(emod**2))/max(np.mean(env),1e-20))})
        result={'key':row['key'],'window_index':wi,'start_s':start,'end_s':end,
                'carrier_search_hz':[lower,upper] if lower is not None else None,'candidate_carrier_hz':carrier,
                'carrier_status': 'constrained spectral hypothesis, not verified melody pitch' if carrier else 'unresolved: no sufficiently clear harmonic ladder in selected window',
                'harmonic_band_power_fraction':hp/float(pb.sum()) if hp is not None else None,**ratios,
                'adaptive_carrier_p10_p50_p90':np.percentile(np.array(adaptive)[:,0],[10,50,90]).tolist() if adaptive else None,
                'adaptive_harmonic_fraction_median':float(np.median(np.array(adaptive)[:,1])) if adaptive else None,
                'slow_acf_peaks':slow_peaks, 'envelope_bands':envs,
                'strongest_spectral_peaks_hz':[round(float(f[i]),2) for i in peaks[:12]]}
        results.append(result)
        fig,axs=plt.subplots(3,1,figsize=(12,8),constrained_layout=True)
        axs[0].plot(np.arange(len(seg))/FS*1000,seg,lw=.7)
        axs[0].set_xlim(0,100);axs[0].set_xlabel('Erste 100 ms im Fenster');axs[0].set_ylabel('Amplitude')
        carrier_text=f'Rasterkandidat {carrier:.1f} Hz (keine bestätigte Melodienote)' if carrier else 'Kein belastbarer Melodieraster-Kandidat'
        axs[0].set_title(f'{row["key"]} | {start:.2f}–{end:.2f} s | '+carrier_text)
        axs[1].plot(f,10*np.log10(np.maximum(power,1e-20)/power.max()),color='black',lw=1)
        if carrier:
            for c in np.arange(carrier,4000,carrier): axs[1].axvline(c,color='teal',lw=.8,alpha=.7)
        axs[1].set_xlim(0,1800);axs[1].set_ylim(-65,3);axs[1].set_xlabel('Hz | grün: ganzzahlige Vielfache des Rasterkandidaten');axs[1].set_ylabel('dB relativ zum Maximum')
        axs[2].plot(lags/FS*1000,ac)
        if carrier:
            for d in [1,2,3,4,5]:
                lag=d/carrier*1000
                if lag<=25: axs[2].axvline(lag,color='teal',alpha=.5)
        axs[2].set_xlim(0,25);axs[2].set_ylim(-1,1);axs[2].set_xlabel('Verzögerung (ms) | grün: T, 2T, …');axs[2].set_ylabel('Normierte Korrelation')
        fig.savefig(OUT/f'{row["key"]}_window_{wi+1}.png',dpi=140);plt.close(fig)
        print('WINDOW',row['key'],start, 'carrier',carrier,'adaptive H',result['adaptive_harmonic_fraction_median'],
              'half/third',ratios,
              'slow',[(round(p['hz'],1),round(p['acf'],2)) for p in slow_peaks[:2]],flush=True)
    return results


def load(row):
    path = SOURCE / row['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row['source_sha256']
    data, rate = sf.read(path, dtype='float64', always_2d=True)
    assert np.isfinite(data).all()
    channel = int(np.argmax(np.mean(data * data, axis=0)))
    g = math.gcd(FS, rate)
    x = signal.resample_poly(data[:, channel], FS // g, rate // g)
    return x, channel, float(np.corrcoef(data.T)[0, 1])


def acf(frame):
    frame = frame - frame.mean()
    size = len(frame)
    corr = signal.correlate(frame, frame, mode='full', method='fft')[size-1:]
    e = np.r_[0., np.cumsum(frame * frame)]
    lags = np.arange(1, min(size // 2, 400) + 1)
    scores = corr[lags] / np.maximum(np.sqrt(e[size-lags] * (e[size]-e[lags])), 1e-20)
    return lags, np.clip(scores, -1, 1)


def frame_analysis(x):
    # Broad band retains timbral irregularity; highpass only removes DC/rumble.
    hp = signal.sosfiltfilt(signal.butter(3, 60, fs=FS, btype='highpass', output='sos'), x)
    records = []
    for pos in range(0, len(x)-N+1, HOP):
        z = hp[pos:pos+N]
        lags, scores = acf(z)
        peaks, _ = signal.find_peaks(scores)
        peaks = peaks[(FS/lags[peaks] >= 50) & (FS/lags[peaks] <= 900)]
        rms = float(np.sqrt(np.mean(z*z)))
        order = sorted(peaks, key=lambda j: -scores[j])
        best = order[0] if order else None
        early = [j for j in peaks if scores[j] >= max(.5, scores[best]-.08)] if best is not None else []
        rec = {'time_s': (pos+N/2)/FS, 'rms_dbfs': 20*np.log10(max(rms,1e-12)),
               'max_acf': float(scores[best]) if best is not None else 0.,
               'strongest_repeat_hz': float(FS/lags[best]) if best is not None else 0.,
               'early_repeat_hz': float(FS/lags[early[0]]) if early else 0.}
        for i in range(3):
            rec[f'candidate_{i+1}_hz'] = float(FS/lags[order[i]]) if len(order)>i else 0.
            rec[f'candidate_{i+1}_acf'] = float(scores[order[i]]) if len(order)>i else 0.
        records.append(rec)
    threshold = max(-60., max(r['rms_dbfs'] for r in records)-30.)
    for rec in records:
        rec['active'] = rec['rms_dbfs'] >= threshold
    return records, threshold


def publish(rows, summary, windows):
    """Publish reviewable results after calculations and source checks."""
    for row in rows:
        assert hashlib.sha256((SOURCE/row['file']).read_bytes()).hexdigest() == row['source_sha256']
    for w in windows:
        assert w['start_s'] < w['end_s']
        if w['harmonic_band_power_fraction'] is not None:
            assert 0 <= w['harmonic_band_power_fraction'] <= 1
            assert 0 <= w['adaptive_harmonic_fraction_median'] <= 1
            lo,hi=w['carrier_search_hz']
            assert lo <= w['candidate_carrier_hz'] <= hi
        assert all(np.isfinite(v['modulation_rms_over_mean']) for v in w['envelope_bands'])
    metrics={'source':'User-supplied CVT MP3s; no assistant auditory classification',
             'method_file':'research/analyze_cvt.py',
             'method_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'method_notes': 'See ANALYSIS.md. Constrained spectral hypotheses are not verified melody pitches; whole-file ACF is not a roughness ranking.',
             'whole_file':summary,'windows':windows}
    (SOURCE/'analysis_metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    cards=[]
    for row in rows:
        key=row['key']
        details=[]
        for w in [w for w in windows if w['key']==key]:
            carrier=f'{w["candidate_carrier_hz"]:.1f} Hz' if w['candidate_carrier_hz'] else 'nicht belastbar'
            mod=' / '.join(f'{v["peak_20_150_hz"]:.0f} Hz'+(' (Suchrand)' if v['peak_near_search_boundary'] else '') for v in w['envelope_bands'])
            winfile=f'{key}_window_{w["window_index"]+1}.png'
            details.append(f'<tr><td>{w["start_s"]:.2f}–{w["end_s"]:.2f} s</td><td>{carrier}</td><td>{mod}</td><td><a href="{winfile}">Details</a></td></tr>')
        cards.append(f'''<section><h2>{html.escape(key.replace('_',' '))}</h2>
<audio controls preload="none" src="../cvt-comparison/{key}.wav"></audio>
<p>Vollständige Hörkopie bei −23 LUFS; Zeitmarken beziehen sich auf diesen Player.</p>
<a href="{key}_overview.png"><img loading="lazy" src="{key}_overview.png" alt="Spektrum und Wiederholraten {key}"></a>
<div class="scroll"><table><thead><tr><th>Zeitfenster</th><th>Rasterkandidat</th><th>Hüllkurvenmaximum: unteres / oberes Band</th><th>Plot</th></tr></thead><tbody>{''.join(details)}</tbody></table></div>
<p><a href="{key}_frames.csv">Zeitaufgelöste Messwerte (CSV)</a></p></section>''')
    page='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CVT – akustische Analyse</title><style>
body{margin:0;background:#111720;color:#e8eef5;font:16px/1.6 system-ui,sans-serif}main{max-width:1120px;margin:auto;padding:28px}h1{line-height:1.2}a{color:#7ed4df}section{margin:26px 0;padding:24px;background:#1a2532;border-radius:12px}img{width:100%;height:auto;background:white}audio{width:100%}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:10px;text-align:left;border-bottom:1px solid #465260}.scroll{overflow:auto}p{max-width:90ch}.note{border-left:4px solid #efbd66;padding-left:16px}
</style><main><h1>CVT: Rauigkeit und melodisches Raster</h1>
<p class="note">Messungen und visuelle Spektralanalyse, kein eigenes Hörurteil. Ein Rasterkandidat ist keine bestätigte gesungene Note. Zusätzliche Spektrallinien und Hüllkurvenbewegungen bestimmen nicht eindeutig die beteiligte Anatomie.</p>
<p><a href="../../research/references/cvt/ANALYSIS.md">Befunde und konkrete DSP-Versuche</a> · <a href="../cvt-comparison/index.html">Pegelangepasster Hörvergleich</a> · <a href="spectrograms.png">Alle Spektrogramme</a> · <a href="windows.json">Detailmessungen (JSON)</a></p>
<p>Die Spektrogramme zeigen den Verlauf der Obertonlinien. Bei den Details stehen zwei Hüllkurvenbänder (300–1200 und 1200–4000 Hz) nebeneinander; ihre Modulationsmaxima wurden zwischen 20 und 150 Hz gesucht. „Suchrand“ bedeutet, dass daraus keine eindeutige innere Modulationsrate abgeleitet wird.</p>
CARDS</main><script>document.querySelectorAll('audio').forEach(a=>a.addEventListener('play',()=>document.querySelectorAll('audio').forEach(b=>{if(a!==b)b.pause()})));</script></html>'''
    (OUT/'index.html').write_text(page.replace('CARDS',''.join(cards)),encoding='utf-8')
    (OUT/'README.md').write_text('# CVT-Analyse\n\n[Analyseansicht](index.html) · [Befunde und nächste DSP-Versuche](../../research/references/cvt/ANALYSIS.md)\n\nReproduktion: `python research/analyze_cvt.py`. Keine eigenen Hörurteile; Rasterkandidaten sind keine bestätigten Melodienoten. Originale unverändert; Quellenprüfsummen und Messwerte: `research/references/cvt/analysis_metrics.json`.\n',encoding='utf-8')
    print(f'Published {len(rows)} recordings, {len(windows)} detail windows; original hashes unchanged.',flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((SOURCE/'comparison_manifest.json').read_text(encoding='utf-8'))
    rows = manifest['rows']
    fig, axes = plt.subplots(4, 2, figsize=(18, 14), constrained_layout=True)
    summary = []
    windows = []
    for idx, row in enumerate(rows):
        x, channel, stereo_corr = load(row)
        windows.extend(local_windows(x,row))
        records, threshold = frame_analysis(x)
        with (OUT/f'{row["key"]}_frames.csv').open('w', newline='', encoding='utf-8') as fh:
            writer = csv.DictWriter(fh, fieldnames=list(records[0]))
            writer.writeheader(); writer.writerows(records)
        active = [r for r in records if r['active']]
        entry = {'key': row['key'], 'source_sha256': row['source_sha256'],
                 'analysis_channel_1based': channel+1, 'stereo_correlation': stereo_corr,
                 'active_threshold_dbfs': threshold, 'active_frames': len(active),
                 'max_acf_p10_p50_p90': np.percentile([r['max_acf'] for r in active], [10,50,90]).tolist(),
                 'active_fraction_acf_above_0_8': float(np.mean([r['max_acf']>.8 for r in active]))}
        summary.append(entry)
        f, t, z = signal.stft(x, FS, window='hann', nperseg=1024, noverlap=960,
                             nfft=4096, boundary=None, padded=False)
        mag = 20*np.log10(np.maximum(np.abs(z), 1e-12))
        top = float(mag.max())
        ax = axes.flat[idx]
        ax.pcolormesh(t, f, mag-top, vmin=-60, vmax=0, shading='auto', cmap='magma', rasterized=True)
        ax.set_ylim(0, 2500); ax.set_xlim(0, len(x)/FS)
        ax.set_title(f'{row["key"]} | CVT {row["voice"]} {row["cvt_number"]}')
        ax.set_ylabel('Hz'); ax.set_xlabel('Zeit (s)')
        fig2, axs = plt.subplots(3, 1, figsize=(14, 8), sharex=True, constrained_layout=True)
        axs[0].plot(np.arange(len(x))/FS,x, lw=.4)
        axs[0].set_ylabel('Amplitude')
        axs[0].set_title(row['key']+' | Pegel / Spektrum / Wiederholung (keine Melodietranskription)')
        axs[1].pcolormesh(t,f,mag-top,vmin=-60,vmax=0,shading='auto',cmap='magma',rasterized=True)
        axs[1].set_ylim(0,4000); axs[1].set_ylabel('Hz')
        times = np.array([r['time_s'] for r in active])
        axs[2].scatter(times,[r['strongest_repeat_hz'] for r in active],c=[r['max_acf'] for r in active],
                       vmin=0,vmax=1,s=5,cmap='viridis', label='Stärkste ACF-Wiederholung')
        axs[2].plot(times,[r['early_repeat_hz'] or np.nan for r in active],'.',ms=2,color='tomato',alpha=.6,label='Frühes starkes Maximum')
        axs[2].set_ylim(40,900); axs[2].set_ylabel('Wiederholrate (Hz)'); axs[2].set_xlabel('Zeit (s)')
        axs[2].legend(loc='upper right',fontsize=8)
        axs[2].set_xlim(0,len(x)/FS)
        fig2.savefig(OUT/f'{row["key"]}_overview.png',dpi=150); plt.close(fig2)
        print(row['key'], 'ACF p10/50/90', np.round(entry['max_acf_p10_p50_p90'],3), flush=True)
    fig.suptitle('CVT: harmonische Linien und zusätzliche Struktur | 64-ms-Hann-Fenster; je Datei 60 dB Dynamik', fontsize=15)
    fig.savefig(OUT/'spectrograms.png',dpi=150); plt.close(fig)
    (OUT/'summary.json').write_text(json.dumps({'analysis_rate': FS, 'frame_ms':80, 'hop_ms':10,
        'warning':'ACF measures repeating waveform patterns, not necessarily vocal-fold F0 or perceived pitch. Active mask does not identify singing or effect segments.',
        'rows':summary},indent=2),encoding='utf-8')
    (OUT/'windows.json').write_text(json.dumps(windows,indent=2),encoding='utf-8')
    publish(rows,summary,windows)


if __name__ == '__main__':
    main()
