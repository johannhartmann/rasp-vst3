"""Generate one self-contained, sample-aligned Web Audio A/B player. Requires FFmpeg."""

from __future__ import annotations

import base64
import json
from pathlib import Path
import subprocess
import tempfile

LABELS = {
    "dry": ["Dry", "Original voice"],
    "old_rattle": ["Rattle", "Previous"],
    "old_creak": ["Creaking", "Previous"],
    "rattle": ["Rattle", "Revised"],
    "creak": ["Creaking", "Revised"],
    "rattle_melodic": ["Rattle", "Repository"],
    "phrase_creak": ["Creaking", "Repository"],
}

PAIRS = [
    ["Rattle", "old_rattle", "rattle"],
    ["Creaking", "old_creak", "creak"],
    ["Original rattle", "rattle_melodic", "rattle"],
    ["Original creaking", "phrase_creak", "creak"],
    ["Rattle vs. creaking", "rattle", "creak"],
]


def build(out, tracks, *, bits=16, lufs=-28):
    """Build the HTML file from a list of {title, note, files, credit} dicts.

    files must map all keys in LABELS to equal-length 48 kHz mono source paths.
    Apply loudness matching before calling. lufs sets the displayed label only.
    """
    if bits not in (16, 24) or not tracks:
        raise ValueError("Provide 16- or 24-bit precision and at least one source")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    metadata = dict(labels=LABELS, pairs=PAIRS, tracks=[])
    with tempfile.TemporaryDirectory(prefix="throat-riot-web-") as temp:
        dest = Path(temp) / "audio.flac"
        for track in tracks:
            missing = set(LABELS) - track["files"].keys()
            if missing:
                raise ValueError(f"{track['title']}: missing {sorted(missing)}")
            entry = {
                k: str(track.get(k, "") or "") for k in ("title", "note", "credit")
            }
            entry["files"] = {}
            n = None
            for key in LABELS:
                path = Path(track["files"][key]).resolve(strict=True)
                subprocess.run(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-v",
                        "error",
                        "-y",
                        "-i",
                        str(path),
                        "-map",
                        "0:a:0",
                        "-map_metadata",
                        "-1",
                        "-c:a",
                        "flac",
                        "-sample_fmt",
                        "s32" if bits == 24 else "s16",
                        "-compression_level",
                        "6",
                        str(dest),
                    ],
                    check=True,
                )
                audio = dest.read_bytes()
                if audio[:4] != b"fLaC":
                    raise ValueError(f"{path}: invalid FLAC")
                # FLAC STREAMINFO contains the exact sample count.
                packed = int.from_bytes(audio[18:26], "big")
                rate, channels = packed >> 44, ((packed >> 41) & 7) + 1
                depth, frames = ((packed >> 36) & 31) + 1, packed & ((1 << 36) - 1)
                if rate != 48000 or channels != 1 or bits != depth or not frames:
                    raise ValueError(
                        f"{path}: expected mono 48 kHz, got {rate} Hz, {channels} ch, {depth} bits, {frames} samples"
                    )
                if n is not None and n != frames:
                    raise ValueError(f"{path}: {frames} samples, expected {n}")
                n = frames
                entry["files"][key] = base64.b64encode(audio).decode("ascii")
            metadata["tracks"].append(entry)
    payload = json.dumps(metadata, ensure_ascii=True, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    level = (
        f"{lufs:g} LUFS".replace("-", "−")
        if isinstance(lufs, (int, float))
        else str(lufs or "Matched")
    )
    from html import escape

    page = (
        HTML.replace("@@LEVEL@@", escape(level))
        .replace("@@BITS@@", str(bits))
        .replace("@@DATA@@", payload)
    )
    out.write_text(page, encoding="utf-8")
    return out


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#101113">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:">
<title>Throat Riot · Rattle and creaking</title>
<link rel="icon" href="data:,">
<style>
*{box-sizing:border-box}
:root{color-scheme:dark;--bg:#101113;--panel:#1a1b1e;--line:#343539;--text:#f4f4f2;--muted:#a3a6ae;--a:#ffb877;--b:#73e7c2;--d:#e8e8ec;--accent:var(--b);--mono:ui-monospace,"SFMono-Regular",Consolas,"Liberation Mono",monospace}
body{margin:0;color:var(--text);background:radial-gradient(ellipse at 75% -40%,#20302d55,transparent 58%),var(--bg);min-height:100vh;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;letter-spacing:-.01em}
button,input,select{font:inherit;color:inherit;cursor:pointer;touch-action:manipulation;min-width:0}
button,select{appearance:none;-webkit-appearance:none;background:none;border:0;padding:0}
button{display:inline-flex;align-items:center;justify-content:center;transition:background .15s,border-color .15s,color .15s;-webkit-tap-highlight-color:transparent}
button:disabled, input:disabled{opacity:.5;cursor:default}
button:active:not(:disabled){filter:brightness(.85)}
button:focus-visible,select:focus-visible,input:focus-visible,.choose:focus-within,.srcname:focus-within{outline:2px solid #fff;outline-offset:3px}
svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0;pointer-events:none}
[hidden]{display:none!important}
.frame{width:min(926px,100%);margin:0 auto;padding:clamp(20px,5vh,54px) 25px max(24px,env(safe-area-inset-bottom))}
header,.spread,.controls,.source,.head,.word,.formats,.times,.fields,.presets,.meta,.switch,.choose,.shortcuts{display:flex;align-items:center}
header,.spread{justify-content:space-between}
header{margin:0 2px 22px}
.word{gap:10px;font-size:21px;font-weight:850;letter-spacing:.09em}
.word svg{width:31px;height:31px;color:var(--b);stroke-width:2.2}
.word span{font-size:15px;letter-spacing:-.02em;color:#b9bbc2;font-weight:500;display:inline-block;border-left:1px solid #404147;padding:0 0 0 14px;margin-left:4px}
.formats{gap:12px;font:12px var(--mono);letter-spacing:.01em;color:var(--muted)}
.dot{height:3px;width:3px;background:#73757b;border-radius:3px}
main{border:1px solid var(--line);border-radius:24px;padding:27px 30px;background:linear-gradient(125deg,#202124 0%,var(--panel) 65%);box-shadow:0 26px 70px #0003}
.head{align-items:flex-start;justify-content:space-between;gap:12px}
.key{font:600 11px/1.3 var(--mono);text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.srcname{position:relative;display:inline-flex;gap:7px;align-items:center;max-width:100%;margin-top:5px;border-radius:4px}
.srcname svg{color:#b4b6bb}
select{position:absolute;inset:0;width:100%;height:100%;opacity:0}
option{background:#242529;color:#f6f7fa}
h1{font-size:clamp(21px,3vw,30px);font-weight:650;letter-spacing:-.035em;line-height:1.16;margin:0}
.source{gap:7px;padding-top:9px}
.icon{color:#bec0c8;width:39px;height:39px;border-radius:10px;flex-shrink:0}
.source button{border:1px solid #3c3e42}
.icon:hover{background:#ffffff0b;color:white}
.note{font-size:14px;color:#b5b7bf;margin:7px 0 0;line-height:1.44}
.wave{isolation:isolate;border-radius:14px;margin-top:19px;height:clamp(112px,17vh,159px);position:relative;background:#101114;box-shadow:inset 0 0 0 1px #ffffff0f;overflow:hidden}
.wave canvas,.wave input{position:absolute;inset:0;width:100%;height:100%;display:block}
.wave input{margin:0;opacity:0;touch-action:none;cursor:crosshair;outline:none}
.wave:focus-within{box-shadow:inset 0 0 0 2px var(--accent)}
#status{position:absolute;inset:0;background:#101114eb;color:var(--muted);display:grid;place-items:center;padding:12px;text-align:center;font:13px/1.45 var(--mono)}
#status.error{color:#ffb1a3}
.controls{gap:8px;margin:12px 0 18px}
#play{background:#f4f4f1;color:#151618;width:48px;height:48px;border-radius:50%;margin-right:4px;flex-shrink:0}
#play:hover{background:white}
#play svg{stroke:none;fill:currentColor;width:23px;height:23px}
#loop[aria-pressed=true]{color:var(--b);background:#73e7c20d}
.times{gap:8px;font:13px var(--mono);font-variant-numeric:tabular-nums;margin-left:8px}
.times span{color:#9598a2}
.gap{flex:1}
.fields{gap:3px}
#volume{appearance:none;-webkit-appearance:none;width:97px;height:30px;margin:0;background:transparent}
#volume::-webkit-slider-runnable-track{height:4px;border-radius:4px;background:linear-gradient(to right,#dbdcdf 0 var(--level,85%),#404145 var(--level,85%) 100%)}
#volume::-webkit-slider-thumb{-webkit-appearance:none;height:13px;width:13px;border-radius:50%;background:#fafafa;margin-top:-4.5px}
#volume::-moz-range-track{height:4px;border-radius:4px;background:#404145}
#volume::-moz-range-progress{height:4px;background:#e8e8e8}
#volume::-moz-range-thumb{height:13px;width:13px;border:0;background:#fafafa;border-radius:50%}
.sub{font-size:13px;color:var(--muted);margin:0 0 11px 1px}
.deck{display:grid;grid-template-columns: .87fr 1.24fr 1.24fr;gap:10px}
.slot{--c:var(--d);--shade:#ffffff0a;background:#151619;min-width:0;display:flex;align-items:stretch;border:1px solid #393b40;border-radius:14px;transition:background .16s,border-color .16s}
.slot.a{--c:var(--a);--shade:#ffb87713}
.slot.b{--c:var(--b);--shade:#73e7c211}
.slot.active{background:var(--shade);border-color:var(--c)}
.slot:hover{border-color:var(--c)}
.switch{flex:1;text-align:left;justify-content:flex-start;gap:13px;padding:18px 4px 18px 16px;min-width:0;border-radius:13px}
.badge{color:var(--c);display:grid;place-items:center;width:34px;height:34px;font-size:17px;font-weight:700;letter-spacing:-.04em;border-radius:9px;background:#ffffff0a;flex-shrink:0}
.active .badge{background:var(--c);color:#16171a}
.take{display:flex;flex-direction:column;min-width:0;gap:3px}
.take strong,.take small{display:block;line-height:1.25;overflow-wrap:anywhere}
.take strong{color:#f5f5f6;font-weight:620;font-size:16px;letter-spacing:-.015em}
.take small{font-size:12px;color:#adb0b8}
.active .take small{color:var(--c)}
.choose{position:relative;justify-content:center;width:39px;border-radius:0 13px 13px 0;color:#a8abb4;flex-shrink:0}
.choose:hover{background:#ffffff08;color:var(--c)}
.choose svg{width:17px}
.panel{padding-top:21px;border-top:1px solid var(--line);margin-top:23px}
.presets{gap:7px;flex-wrap:wrap;margin-top:11px}
.pair{font-size:13px;font-weight:520;border-radius:9px;border:1px solid #3a3b40;padding:8px 12px;color:#d0d2d7;background:#ffffff03;white-space:nowrap;letter-spacing:-.01em}
.pair:hover{border-color:#82848b;color:#fff}
.pair[aria-pressed=true]{color:#18191b;background:#eceef0;border-color:#eceef0}
.meta{gap:9px;margin:18px 4px 6px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;font-size:12px;color:#94969e}
#credit{overflow-wrap:anywhere;flex:1;min-width:min(100%,260px)}
.shortcuts{gap:5px;flex-wrap:wrap}
kbd{padding:3px 5px;border-radius:5px;border:1px solid #3c3e43;line-height:1;font-family:var(--mono);color:#c6c7cb}
.pad{width:4px}
@media(min-width:861px){.pair{flex:auto}}
@media(max-height:790px) and (min-width:701px){.frame{padding-top:20px}header{margin-bottom:15px}.wave{height:122px}main{padding:22px 26px}.controls{margin-bottom:13px}.panel{padding-top:17px;margin-top:18px}.switch{padding-top:15px;padding-bottom:15px}.meta{margin-top:14px}}
@media(max-width:700px){.frame{padding:18px 14px max(16px,env(safe-area-inset-bottom))}main{padding:19px 16px;border-radius:19px}header{margin:0 3px 16px}.word{font-size:18px;gap:7px}.word svg{width:27px;height:27px}.word span{font-size:13px;margin-left:1px;padding-left:9px}.formats{font-size:11px;gap:7px}.bits{display:none}.wave{height:119px;margin-top:16px}.note{font-size:13px}.source{gap:4px;padding-top:4px}.source .icon{width:33px;height:35px}.controls{gap:4px;margin:11px 0 15px}.times{gap:6px;margin-left:4px;font-size:12px}.deck{gap:7px;grid-template-columns:.73fr 1.2fr 1.2fr}.slot{border-radius:12px;position:relative}.switch{align-items:flex-start;flex-direction:column;padding:11px 9px;gap:10px}.take small{font-size:11.5px}.take strong{font-size:14px}.choose{position:absolute;right:0;top:0;width:40px;height:46px;color:#babcc3}.badge{width:29px;height:29px;font-size:15px}.sub{font-size:12px;margin:0 0 9px}.panel{padding-top:17px;margin-top:18px}.pair{padding:9px 5px;min-height:39px;font-size:12px}.presets{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}.shortcuts{display:none}.meta{font-size:11.5px;margin:13px 3px}.head{gap:6px}.key{font-size:10px}#volume{width:72px}}
@media(max-width:495px){#volume{display:none}.fields{gap:0}.times{font-size:11.5px}.formats{letter-spacing:-.04em}.wave{height:110px}.icon{width:35px}#play{width:43px;height:43px}}
@media(max-width:366px){.frame{padding:13px 9px}main{padding:14px 11px}.word span{display:none}.wave{height:94px}.take strong{font-size:13px}.take small{font-size:11px}.badge{width:26px;height:26px}.switch{padding:10px 7px}.times{font-size:11px;gap:4px;margin-left:1px}.choose{width:33px;height:44px}.controls{gap:2px}.pair{font-size:11.5px}.sub{font-size:11.5px}}

/* Margin fallbacks for older embedded Chromium and WebKit without flex gaps. */
@supports not (aspect-ratio:1/1){
 .word,.formats,.times,.source,.srcname,.controls,.switch,.take,.shortcuts{gap:0}
 .word svg{margin-right:8px}.word span{margin-left:11px}.dot{margin:0 10px}.source button+button{margin-left:7px}.srcname svg{margin-left:7px}
 .controls>button{margin-right:7px}.times span:first-of-type{margin:0 6px}
 .take small{margin-top:3px}.badge{margin-right:12px}
 .shortcuts kbd{margin:0 4px}
 @media(min-width:701px){.presets{gap:0;margin:7px -3px -3px}.pair{margin:3px}}
 @media(max-width:700px){.badge{margin:0 0 8px}.controls>button{margin-right:3px}.dot{margin:0 6px}}
}

/* Each preset is a full touch target, including the control pair. */
.presets{display:grid;grid-template-columns:repeat(2,minmax(0,1fr)) repeat(3,minmax(0,1.3fr));gap:7px;margin:10px 0 0}
.pair{margin:0;padding:9px 5px;min-height:42px}
#cue{color:#b4b8bf;font-size:13px;margin:11px 1px 0;line-height:1.45}
.choose{min-width:44px}
.choose svg{width:18px;height:18px}
@media(max-width:700px){
 .presets{grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:8px}
 .pair{min-height:42px;font-size:13px;padding:8px 3px}
 .pair:last-child{grid-column:1/-1}
 #cue{font-size:12px;margin:10px 0 0}
 .switch{padding:10px 9px}
 .choose{width:44px;height:45px}
 .source button{width:38px;height:38px}
 .panel{padding-top:14px;margin-top:15px}
 .controls{margin-bottom:13px}
 .wave{height:100px;margin-top:13px}
 .word span{font-size:12px}
 .sub{font-size:12px}
}
@media(max-width:410px){
 .word span{font-size:11.5px}
 .formats{font-size:10px;gap:6px}
 .word{font-size:16px;gap:6px}
 .badge{height:28px;width:28px}
}
@media(max-width:366px){
 .word span{display:inline-block;font-size:11px;padding-left:7px}
 .word svg{width:21px}
 .source .icon{width:32px;height:34px}
 .choose{width:40px;min-width:40px;height:42px}
 .switch{padding:9px 6px}
 .pair{font-size:12px;min-height:39px}
 .wave{height:81px}
 .formats{font-size:9.5px}
 .sub{font-size:11px}
}
</style>
</head>
<body>
<svg style="position:absolute;width:0;height:0" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">
<defs>
<symbol id="i-down" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></symbol>
<symbol id="i-play" viewBox="0 0 24 24"><path d="M7 4.5a1 1 0 0 1 1.51-.86l12 7.5a1 1 0 0 1 0 1.72l-12 7.5A1 1 0 0 1 7 19.5Z"/></symbol>
<symbol id="i-pause" viewBox="0 0 24 24"><rect x="5.5" y="4" width="4.5" height="16" rx="1"/><rect x="14" y="4" width="4.5" height="16" rx="1"/></symbol>
<symbol id="i-vol" viewBox="0 0 24 24"><path d="M3 9h4l5-4v14l-5-4H3zM15.5 8.5a5 5 0 0 1 0 7m3-10a9 9 0 0 1 0 13"/></symbol>
<symbol id="i-mute" viewBox="0 0 24 24"><path d="M3 9h4l5-4v14l-5-4H3zM16 9l6 6m0-6-6 6"/></symbol>
</defs>
</svg>
<div class="frame">
<header>
<div class="word"><svg viewBox="0 0 30 30" aria-hidden="true"><path d="M2 13v5m4-9v12m4-17v22m4-17v11m4-15v18m4-13v10m4-7v4"/></svg>THROAT RIOT<span>Rattle &amp; creaking</span></div>
<div class="formats"><span>48 kHz</span><i class="dot bits"></i><span class="bits">@@BITS@@ bit</span><i class="dot"></i><span>@@LEVEL@@</span></div>
</header>
<main>
<div class="head">
<div>
<div class="key" id="counter">Source</div>
<div class="srcname">
<h1 id="title"></h1><svg hidden id="drop" aria-hidden="true"><use href="#i-down"/></svg>
<select id="track" aria-label="Select a recording"></select>
</div>
</div>
<div class="source" id="step">
<button class="icon" id="prev" title="Previous recording" aria-label="Previous recording"><svg aria-hidden="true"><path d="m14 6-6 6 6 6"/></svg></button>
<button class="icon" id="next" title="Next recording" aria-label="Next recording"><svg aria-hidden="true"><path d="m10 6 6 6-6 6"/></svg></button>
</div>
</div>
<p class="note" id="note"></p>
<div class="wave">
<canvas id="wave" aria-hidden="true"></canvas>
<input type="range" min="0" max="1" step="0.001" value="0" id="seek" aria-label="Playback position">
<div id="status" role="status">Preparing audio…</div>
</div>
<div class="controls">
<button id="play" disabled title="Play or pause (Space)" aria-label="Play"><svg aria-hidden="true"><use href="#i-play"/></svg></button>
<button id="restart" class="icon" title="Return to start" aria-label="Return to start"><svg aria-hidden="true"><path d="M5 5v14m14-13-10 6 10 6z"/></svg></button>
<button id="loop" class="icon" title="Loop (L)" aria-label="Loop" aria-pressed="true"><svg aria-hidden="true"><path d="m16 2 3.5 3.5L16 9m3.5-3.5h-12a5 5 0 0 0-5 5v2M8 22l-3.5-3.5L8 15m-3.5 3.5h12a5 5 0 0 0 5-5v-2"/></svg></button>
<div class="times"><output id="current">0:00.00</output><span>/</span><span id="total">0:00.00</span></div>
<div class="gap"></div>
<div class="fields">
<button class="icon" id="mute" title="Mute" aria-label="Mute"><svg aria-hidden="true"><use href="#i-vol"/></svg></button>
<input id="volume" type="range" min="0" max="100" step="1" value="85" aria-label="Volume">
</div>
</div>
<div class="sub">Switch between Dry, A and B while the voice plays.</div>
<div class="deck" id="deck"></div>
<section class="panel">
<div class="key">Comparisons</div>
<div class="presets" id="pairs"></div>
<p id="cue" aria-live="polite"></p>
</section>
</main>
<footer class="meta"><span id="credit"></span>
<span class="shortcuts"><kbd>Space</kbd> Play <span class="pad"></span><kbd>D</kbd> Dry <span class="pad"></span><kbd>A</kbd><kbd>B</kbd> Switch <span class="pad"></span><kbd>L</kbd> Loop</span>
</footer>
</div>
<script id="data" type="application/json">@@DATA@@</script>
<script>
'use strict';
const $=id=>document.getElementById(id);
const {labels,pairs,tracks}=JSON.parse($('data').textContent);
$('data').remove();
const ids=Object.keys(labels);
const slotIds=['D','A','B'], choices={D:'dry',A:pairs[0][1],B:pairs[0][2]};
let active='B', trackIndex=0, generation=0, buffers={}, ready=false, duration=0;
let engine=null, gain=null, group=null, at=0, loop=true, priorVolume=85, anim=0;
const icon=(button,id)=>$(button).querySelector('use').setAttribute('href','#i-'+id);
const pad=n=>String(n).padStart(2,'0');
const fmt=s=>Math.floor(s/60)+':'+pad(Math.floor(s)%60)+'.'+pad(Math.floor(s*100+1e-6)%100);
const pressed=(button,value)=>button.setAttribute('aria-pressed',String(value));
const clamp=(x,lo,hi)=>Math.max(lo,Math.min(x,hi));
function showError(error){
  console.error(error);
  $('status').className='error';
  $('status').textContent='Audio could not start. Open the saved file in a current desktop or mobile browser.';
  $('status').hidden=false;
}
function makeDeck(){
  for(const key of slotIds){
    const el=document.createElement('div');
    el.className='slot '+key.toLowerCase(); el.id='slot'+key;
    el.innerHTML='<button class="switch" id="listen'+key+'"><span class="badge">'+key+'</span><span class="take"><strong></strong><small></small></span></button>';
    el.querySelector('button').onclick=()=>selectSlot(key);
    if(key!=='D'){
      el.insertAdjacentHTML('beforeend','<label class="choose"><svg aria-hidden="true"><use href="#i-down"/></svg><select id="sel'+key+'" aria-label="Choose take '+key+'"></select></label>');
      const select=el.querySelector('select');
      for(const id of ids){const [name,who]=labels[id]; select.add(new Option(name+' · '+who,id));}
      select.onchange=()=>{choices[key]=select.value;selectSlot(key);select.blur()};
    }
    $('deck').append(el);
  }
  pairs.forEach(([name,a,b],idx)=>{
    const el=document.createElement('button');
    el.className='pair'; el.textContent=name; el.id='pair'+idx;
    el.title=labels[a].join(' · ')+' → '+labels[b].join(' · ');
    el.onclick=()=>{choices.A=a;choices.B=b;selectSlot(active==='D'?'B':active)};
    $('pairs').append(el);
  });
  tracks.forEach((tr,i)=>$('track').add(new Option(tr.title,i)));
  $('step').hidden=$('track').hidden=tracks.length<2;
  if(tracks.length>1)$('drop').removeAttribute('hidden');
  $('track').onchange=()=>{loadTrack(+$('track').value);$('track').blur()};
  $('prev').onclick=()=>loadTrack((trackIndex+tracks.length-1)%tracks.length);
  $('next').onclick=()=>loadTrack((trackIndex+1)%tracks.length);
}
function selectSlot(key){
  active=key;
  document.documentElement.style.setProperty('--accent','var(--'+key.toLowerCase()+')');
  for(const k of slotIds){
    const button=$('listen'+k),[name,who]=labels[choices[k]];
    $('slot'+k).classList.toggle('active',key===k);pressed(button,key===k);
    button.querySelector('strong').textContent=name;
    button.querySelector('small').textContent=who;
    button.setAttribute('aria-label','Listen to '+k+', '+name+', '+who);
    if(k!=='D')$('sel'+k).value=choices[k];
  }
  pairs.forEach(([,a,b],idx)=>pressed($('pair'+idx),choices.A===a&&choices.B===b));
  const match=pairs.findIndex(([,a,b])=>choices.A===a&&choices.B===b);
  const cues=[
    'Listen for a series of quick taps within the sustained vowel.',
    'Listen for uneven pulses as the voice starts or trails off.',
    'A uses the repository’s melodic rattle. B uses the revised rattle.',
    'A uses the repository’s phrase renderer. B uses the revised creaking.',
    'Both takes use the revised model. Compare the taps in A with the uneven pulses in B.'
  ];
  $('cue').textContent=cues[match]||'Choose any two takes from the menus in A and B.';
  if(group){
    const now=engine.currentTime;
    for(const id of ids)ramp(group.nodes[id],Number(id===choices[key]),now,.016);
  }
  cacheWave(); draw();
}
// Use the same audio-clock ramp for every channel, even after rapid switching.
function ramp(node,target,now,seconds){
  const g=node.gain, last=node._ramp;
  const from=last?last.from+(last.to-last.from)*clamp((now-last.start)/last.span,0,1):g.value;
  g.cancelScheduledValues(now);g.setValueAtTime(from,now);g.linearRampToValueAtTime(target,now+seconds);
  node._ramp={from,to:target,start:now,span:seconds};
}
function pos(){
  if(!group)return at;
  const t=group.startOffset+Math.max(0,engine.currentTime-group.startTime);
  return t%duration;
}
function reflect(){
  icon('play',group?'pause':'play');$('play').setAttribute('aria-label',group?'Pause':'Play');
  cancelAnimationFrame(anim);draw();if(group)anim=requestAnimationFrame(tick);
}
function tick(){draw();if(group)anim=requestAnimationFrame(tick)}
function stop(){
  if(!group)return;
  at=pos();
  const old=group, now=engine.currentTime;
  group=null;
  ramp(old.bus,0,now,.009);
  for(const src of old.sources)src.stop(now+.011);
  reflect();
}
function start(offset){
  if(!ready||!engine)return;
  stop();
  const bus=engine.createGain(), sources=[], nodes={};
  bus.gain.value=0;bus.connect(gain);
  // All variants run on the audio thread, sample-aligned, even if temporarily silent.
  for(const id of ids){
    const src=engine.createBufferSource(), node=engine.createGain();
    src.buffer=buffers[id]; src.loop=loop;
    node.gain.value=Number(id===choices[active]);
    src.connect(node);node.connect(bus);sources.push(src);nodes[id]=node;
  }
  const startTime=engine.currentTime+.006;
  const startOffset=Math.round((offset>=duration?0:offset)*48000)/48000;
  group={bus,sources,nodes,startTime,startOffset};
  sources[0].onended=()=>{bus.disconnect();if(group&&group.bus===bus){group=null;at=0;reflect()}};
  for(const src of sources)src.start(startTime,startOffset);
  ramp(bus,1,startTime,.009);reflect();
}
function transport(){
  if(!ready)return;
  if(group){stop();return}
  try{
    if(!engine){
      engine=new (window.AudioContext||window.webkitAudioContext)({sampleRate:48000});
      gain=engine.createGain();gain.gain.value=+$('volume').value/100;gain.connect(engine.destination);
    }
    engine.resume().catch(showError);
    start(at);
  }catch(e){showError(e)}
}
function seek(t){
  if(!ready)return;
  const v=clamp(t,0,duration-1/48000);
  if(group)start(v);else{at=v;draw()}
}
function volume(value){
  $('volume').value=value;$('volume').style.setProperty('--level',value+'%');
  if(value>0)priorVolume=value;
  icon('mute',value?'vol':'mute');
  $('mute').title=value?'Mute':'Unmute';$('mute').setAttribute('aria-label',$('mute').title);
  if(gain)ramp(gain,value/100,engine.currentTime,.012);
}
$('play').onclick=transport;
$('restart').onclick=()=>seek(0);
$('loop').onclick=()=>{loop=!loop;pressed($('loop'),loop);if(group)for(const src of group.sources)src.loop=loop};
$('mute').onclick=()=>volume(+$('volume').value?0:priorVolume);
$('volume').oninput=e=>volume(+e.target.value);
$('seek').oninput=e=>seek(+e.target.value);
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.repeat||e.target.tagName==='SELECT')return;
  const k=e.key.toUpperCase();
  if(k===' '){e.preventDefault();transport()}
  else if(slotIds.includes(k))selectSlot(k);
  else if(k==='L')$('loop').click();
  else if(k==='HOME'&&e.target.tagName!=='INPUT'){e.preventDefault();seek(0)}
});
const wave=$('wave'), ctx=wave.getContext('2d');
const base=document.createElement('canvas'),lit=document.createElement('canvas');
let color='#73e7c2',dpr=1;
function cacheWave(){
  if(!ready)return;
  dpr=Math.min(window.devicePixelRatio||1,3);
  const w=Math.round(wave.clientWidth*dpr), h=Math.round(wave.clientHeight*dpr);
  if(!(w&&h))return;
  for(const c of [base,lit,wave]){c.width=w;c.height=h}
  color={D:'#e8e8ec',A:'#ffb877',B:'#73e7c2'}[active];
  const data=buffers[choices[active]].getChannelData(0);
  const n=Math.max(1,Math.floor(w/(dpr*(w/dpr<520?2.45:3.1))));
  const peaks=new Float32Array(n);
  let largest=.00001;
  for(let i=0;i<n;++i){
    const end=Math.floor((i+1)*data.length/n);
    let pk=0;
    for(let j=Math.floor(i*data.length/n);j<end;j++)pk=Math.max(pk,Math.abs(data[j]));
    peaks[i]=pk; largest=Math.max(largest,pk);
  }
  for(const c of [base,lit]){
    const g=c.getContext('2d'), mid=h/2;
    g.fillStyle='#25262a';
    for(let i=1;i<8;i++){const x=Math.round(i*w/8);g.fillRect(x,0,1,h)}
    g.fillRect(0,Math.floor(mid),w,1);
    g.fillStyle='#54555b';
    for(let i=1;i<40;i++){
      const len=(i%5===0?7:3)*dpr,x=Math.round(i*w/40);
      g.fillRect(x,0,dpr,len);g.fillRect(x,h-len,dpr,len);
    }
    g.fillStyle=c===lit?color:'#858a94';
    for(let i=0;i<n;i++){
      const y=Math.max(1,Math.round(h*.405*Math.pow(peaks[i]/largest,.70)));
      const x=Math.round(i*w/n), x2=Math.round((i+1)*w/n);
      g.fillRect(x,Math.round(mid)-y,Math.max(1,x2-x-Math.round(dpr)),2*y);
    }
  }
}
function draw(){
  if(!ready)return;
  const t=pos(),w=wave.width,h=wave.height,x=Math.round(w*t/duration);
  $('current').textContent=fmt(t);$('seek').value=String(t);
  $('seek').setAttribute('aria-valuetext',fmt(t)+' of '+fmt(duration));
  ctx.clearRect(0,0,w,h);ctx.drawImage(base,0,0);
  if(x>0)ctx.drawImage(lit,0,0,x,h,0,0,x,h);
  ctx.fillStyle=color;ctx.fillRect(Math.max(0,x-dpr),0,2*dpr,h);
  ctx.beginPath();ctx.moveTo(x-5*dpr,0);ctx.lineTo(x+5*dpr,0);ctx.lineTo(x,7*dpr);ctx.fill();
}
window.addEventListener('resize',()=>{cacheWave();draw()});
function bytes(s){
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s).buffer;
  const raw=atob(s), a=new Uint8Array(raw.length);
  for(let i=0;i<a.length;i++)a[i]=raw.charCodeAt(i);
  return a.buffer;
}
async function loadTrack(i){
  const run=++generation, resume=!!group;
  stop();trackIndex=i;at=0;ready=false;buffers={};
  const item=tracks[i]; $('track').value=i;
  $('counter').textContent=tracks.length>1?'Source '+pad(i+1)+' / '+pad(tracks.length):'Source';
  $('title').textContent=item.title;$('credit').textContent=item.credit;
  $('note').textContent=item.note;$('note').hidden=!item.note;
  $('status').hidden=false;$('status').className='';$('status').textContent='Preparing audio…';
  $('play').disabled=$('seek').disabled=true;$('current').textContent=$('total').textContent='0:00.00';
  try{
    const audio=new (window.OfflineAudioContext||window.webkitOfflineAudioContext)(1,128,48000);
    const decoded={};
    for(let j=0;j<ids.length;j++){
      const id=ids[j];
      const b=await audio.decodeAudioData(bytes(item.files[id]));
      if(run!==generation)return;
      // Taper only the outer 3 ms to keep loop boundaries free from clicks.
      const raw=b.getChannelData(0), last=raw.length-1;
      for(let k=0;k<Math.min(144,raw.length/2);k++){
        const f=.5-.5*Math.cos(Math.PI*k/144);
        raw[k]*=f;raw[last-k]*=f;
      }
      decoded[id]=b;
      if(decoded.dry.length!==b.length)throw Error('Mismatched audio buffer lengths');
      $('status').textContent='Preparing audio · '+Math.round(100*(j+1)/ids.length)+'%';
    }
    buffers=decoded;duration=buffers.dry.duration;
    $('total').textContent=fmt(duration);$('seek').max=duration;
    $('status').hidden=true;$('play').disabled=$('seek').disabled=false;
    ready=true;cacheWave();draw();if(resume)start(0);
  }catch(e){if(run===generation)showError(e)}
}
makeDeck();selectSlot('B');loadTrack(0);
</script>
</body>
</html>"""
