"""Build a standalone index for the local A/B renders without a web server."""
import json
from html import escape
from pathlib import Path
from urllib.parse import quote


SETTINGS = dict(rasp=[.55], growl=[0,.58], creak=[0,0,.92],
                melodic=[0,0,0,1], bold=[0,0,0,1,1], auto=[.7,.68,0,0,0,1])


def trial_keys(meta):
    # Older trial sets used localized file names. Identify each trial by
    # its unique control vector, preserving the original blind assignment.
    stored = meta['settings']
    keys = {tuple(values): name for name,values in stored.items()}
    if len(stored)!=len(SETTINGS) or set(keys)!=set(map(tuple, SETTINGS.values())):
        raise ValueError('Unexpected trial controls')
    return {name:keys[tuple(values)] for name,values in SETTINGS.items()}


effects = {'rasp': 'Rasp', 'growl': 'Growl', 'creak': 'Creaking',
           'melodic': 'Rattle · Melodic', 'bold': 'Rattle · Bold',
           'auto': 'Auto'}


def create_page(root):
    rows = []
    for path in sorted(root.glob('*/key.json')):
        settings = json.loads(path.read_text(encoding='utf-8'))
        name = path.parent.name
        heading = escape(name.replace("_", " ").title())
        anchor = path.with_name("dry.wav").is_file()
        rows.append(f'<article data-take="{escape(name)}"><h2>{heading}</h2>')
        if anchor:
            rows.append(f'<label class="dry">Original<audio controls preload="none" '
                        f'src="{quote(name)}/dry.wav"></audio></label>')
        keys = trial_keys(settings)
        for effect, label in effects.items():
            plugin = settings[keys[effect]]['plugin']
            assert plugin in ('A', 'B')
            rows.append(f'<section data-effect="{effect}"><h3>{label}</h3>')
            for tag in 'AB':
                wav = path.with_name(f'{keys[effect]}-{tag}.wav')
                if not wav.is_file():
                    raise FileNotFoundError(wav)
                url = quote(wav.relative_to(root).as_posix())
                rows.append(f'<label>{tag}<audio controls preload="none" src="{url}"></audio></label>')
            rows.append(f'<details><summary>Reveal</summary>{plugin} is the plug-in.</details>')
            if anchor:
                rows.append('<button type="button">Mark time</button>')
            rows.append('</section>')
        rows.append('</article>')
    if not rows:
        raise ValueError('No A/B pairs available')
    (root/'index.html').write_text("""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Whisky and Cigars · Listening comparison</title>
<style>
body{background:#161817;color:#faf4e9;font:1rem/1.5 system-ui;margin:2rem auto;padding:0 4%;max-width:70rem}
h2{color:#f4a35a;margin:3rem 0 .4rem}h3{font-size:1rem;margin:0}
section{display:grid;grid-template-columns:12rem 1fr 1fr 11rem;align-items:center;
 gap:1rem;border-top:1px solid #444;padding:1rem 0}
summary{cursor:pointer;color:#f4a35a}
label{display:flex;align-items:center;gap:.7rem;font-weight:bold}
audio{width:100%;height:2.6rem;min-width:0}
.dry{max-width:38rem;color:#8bdfcd;padding:1rem 0}
button,select,input{font:inherit;color:inherit;background:#283330;border:1px solid #57605a;
 border-radius:.4rem;padding:.38rem .6rem;min-width:0}
button{cursor:pointer;color:#abefdc}button:hover{background:#344a43}
section button{font-size:.87rem;grid-column:1;grid-row:2;margin-top:-1rem}
aside{position:sticky;top:0;padding:1rem 0;background:#161817;z-index:2}
.note{grid-column:1 / -1;display:grid;grid-template-columns:8rem 11rem 1fr;gap:.6rem;align-items:center}
@media(max-width:980px){section,.note{grid-template-columns:1fr}section button{grid-row:auto;margin:0}}
</style><h1>Whisky and Cigars · Listening comparison</h1>
<p>Each pair contains the VST3 and offline renders at the same loudness.
The order is random. Switching versions of the same voice keeps the
playback position. Listen first, then reveal the answer.</p>
<aside hidden><button id="save" type="button">Download notes</button>
<span id="status">Notes stay in memory until you close the page.</span></aside>
""" + '\n'.join(rows) + """
<script>
let active;
const notes = [];
const statusLine = document.querySelector('#status');
if (document.querySelector('.dry')) document.querySelector('aside').hidden=false;
for (const button of document.querySelectorAll('section button')) {
    button.addEventListener('click', () => {
        const section=button.closest('section');
        if (!active || active.closest('section')!==section) {
            statusLine.textContent='Play A or B in this row first.';
            return;
        }
        const time=active.currentTime.toFixed(3);
        const tag=active.parentNode.firstChild.textContent;
        const row=document.createElement('div');
        row.className='note';
        const category=document.createElement('select');
        category.setAttribute('aria-label','Criterion');
        for (const criterion of ['Melody','Vowel tone','Consonants','Effect strength','Artifacts'])
            category.add(new Option(criterion,criterion));
        const comment=document.createElement('input');
        comment.placeholder='What do you hear?';
        comment.setAttribute('aria-label','Listening note');
        row.append(tag+' · '+time+' s',category,comment);
        section.append(row);
        notes.push({take:section.closest('article').dataset.take, effect:section.dataset.effect,
                    tag,time,category,comment});
        statusLine.textContent='Notes in memory '+notes.length;
        comment.focus();
    });
}
document.querySelector('#save').addEventListener('click',()=>{
    const data=notes.map(n=>({take:n.take,effect:n.effect,version:n.tag,seconds:Number(n.time),
                              criterion:n.category.value,note:n.comment.value}));
    if (!data.length) {statusLine.textContent='No notes yet.';return;}
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    link.download='whisky-and-cigars-Listening-Notes.json';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
});
document.addEventListener('play', event => {
    const next = event.target;
    if (active && active !== next && !active.paused) {
        active.pause();
        if (next.closest('article') === active.closest('article')) {
            next.currentTime = active.currentTime;
        }
    }
    active = next;
}, true);
</script></html>""", encoding='utf-8')


if __name__ == '__main__':
    create_page(Path('build/listen'))
