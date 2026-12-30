"""Verify the renders, assemble short examples and write a local audition page."""
import json
import numpy as np
import soundfile as sf
from render_phrase_motion import OUT, ROOT, SR, SINGERS, DEPTHS, sha, true_peak

NAMES = dict(dry='Original',auto='Automatik',rasp='Rasp',growl='Growl',
             creak='Creaking',rattle='Rattle · bisher',gruppen='Rattle · Gruppen',
             melodisch='Rattle · melodisch',markant='Rattle · markant',
             manual='Handfassung',old='Frühere Mischung')


def montage(name, cuts):
    audio = []
    for take, offset, keys in cuts:
        for key in keys:
            x,s = sf.read(OUT/take/(key+'.wav'),start=round(offset*SR),frames=round(4.5*SR))
            assert s==SR and len(x)==round(4.5*SR)
            x[:960] *= np.linspace(0,1,960)
            x[-3840:] *= np.linspace(1,0,3840)
            audio.extend([x,np.zeros(SR//2)])
    y = np.concatenate(audio)
    assert true_peak(y)<-1
    sf.write(OUT/name,y,SR,subtype='PCM_24')


def page():
    manifest = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
    assert len(manifest['records'])==len(SINGERS)*len(DEPTHS)
    assert all(sha(OUT/r['file'])==r['sha256'] for r in manifest['records'])
    assert all(sha(ROOT/'research'/f)==h for f,h in manifest['code'].items())
    montage('Automatik.wav',[(t,a,['dry','auto']) for t,a in
                             [('emvd_high',9.65),('mid11',.05),('high24',.02)]])
    montage('Farben.wav',[('emvd_high',9.65,list(NAMES)[:7])])
    groups = json.loads((OUT/'gruppen.json').read_text(encoding='utf8'))
    rattle = json.loads((OUT/'rattle.json').read_text(encoding='utf8'))
    assert all(sha(ROOT/'research'/f)==h for f,h in rattle['code'].items())
    assert len(rattle['records'])==2*len(SINGERS)
    for row in rattle['records']:
        assert sha(OUT/row['file'])==row['sha256']
        assert sha(OUT/row['take']/'controls.csv')==row['controls_sha256']
    montage('Rattle-AB.wav',[(t,a,['dry','gruppen','melodisch','markant']) for t,a in
                              [('emvd_high',9.65),('mid11',.05),('female',2.62)]])
    data = {}
    for take,label,*_ in SINGERS:
        paths = {k:f'{take}/{k}.wav' for k in DEPTHS}
        paths['gruppen'] = f'{take}/gruppen.wav'
        for key in ('melodisch','markant'):
            paths[key] = f'{take}/{key}.wav'
        assert sha(OUT/paths['gruppen'])==groups[take]['sha256']
        for key,source in [('manual','akzente'),('old','blend')]:
            rel = f'../vocal-motion/{take}/{source}.wav'
            if (OUT/rel).is_file():
                paths[key] = rel
        x,s = sf.read(OUT/paths['dry'])
        assert all(sf.info(OUT/file).frames==len(x) for file in paths.values())
        curves = np.loadtxt(OUT/take/'controls.csv',delimiter=',',skiprows=1)
        def reduce(values):
            return [round(float(y.max()),3) for y in np.array_split(values,650)]
        data[take] = dict(label=label,paths=paths,duration=len(x)/s,
                          wave=reduce(abs(x)/abs(x).max()), ctrl=[reduce(c) for c in curves.T[1:]])
    html = (ROOT/'research/phrase_player.html').read_text(encoding='utf8')
    (OUT/'index.html').write_text(html.replace('__TAKES__',json.dumps(data,ensure_ascii=False))
                                  .replace('__NAMES__',json.dumps(NAMES)),encoding='utf8')


if __name__ == '__main__':
    page()
