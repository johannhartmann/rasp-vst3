# Rattle on sung vowels

[60 seconds of comparison](../build/phrase-motion/Rattle-AB.wav) ·
[Listening page with nine voices](../build/phrase-motion/index.html) ·
[Measurements and checksums](../build/phrase-motion/rattle.json)

**The earlier listening test favored Melodic.** On the long final note of EMVD 3 High, the vowel remains recognizable as the roll opens into individual rough accents. Bold gives the pulses more weight. The Ah still sounds nasal in places. The treatment is subtle on quiet or short notes. The more extreme CVT examples have a different character.

| Source and offset | Original | Former groups | Melodic | Bold |
|---|---:|---:|---:|---:|
| EMVD 3 High from 9.65 s | 0 s | 5 s | 10 s | 15 s |
| EMVD 11 Mid from 0.05 s | 20 s | 25 s | 30 s | 35 s |
| Soft voice from 2.62 s | 40 s | 45 s | 50 s | 55 s |

Each excerpt lasts 4.5 seconds, with brief fades and a half-second gap. Gain comes from the full takes at −26 LUFS. Listen from 5 to 20 seconds to compare the previous groups with the new accents.

## Design

In the male CVT rattle, several upper-mid accents occur about 0.2 s apart from 2.7 s onward. One analysis window also shows fast modulation around 71–80 Hz. In the female recording, the rough passage has strong components near 3.3 kHz and later near 1.5 kHz. The earlier Groups version mainly emphasized energy below 1.4 kHz in the high EMVD ending. These different voices and vowels suggested testing two time scales and moving resonances. They cannot establish the physiology.

Early versions added a nasal “ha” to closed vowels. The [offline processor](rattle_motion.py) adapts resonance to existing harmonics. All audio comes from the singer. Irregular motion near 73 Hz enters first. Groups near 5–9 Hz develop on sustained vowels as resonances move. Strong low partials reduce the effect. The shared accent envelope comes from the [third series](PHRASE_MOTION.md), which retains the earlier four effects and Rasp/Growl automation.

## Listening and limits

The original evaluation used 16 kHz mono listening copies of all 18 complete variants and the montage. Frequencies above 8 kHz were outside that evaluation. Four alternatives were shuffled for each familiar excerpt, with one pass each. The preference for Melodic on the soft voice mainly reflected its light touch.

| Excerpt | Order of listening | Selections |
|---|---|---:|
| Ah 0–2,49 s | Previous, groups, Bold, Melodic | 4 |
| EMVD 3 High 10.05–13.85 s | Bold, Groups, Melodic, Previous | 3 |
| EMVD 11 Mid 0,4–4,6 s | Bold, Melodic, Previous, Groups | 2 |
| Soft voice 0.13–3.13 s | Groups, Bold, Previous, melodic | 4 |
| EMVD 8 High 9,85–13,65 s | Bold, Melodic, Groups, Previous | 2 |

Agreement with the dry pitch tracker within 50 cents ranged from 91.5–100% for Melodic and 87.8–100% for Bold. Protecting low partials improved the Ah from 64.1% to 94.2% for Melodic. Use these measurements to flag possible pitch changes.

Exports are 48 kHz mono PCM24 with a maximum estimated true peak near −5 dBTP. Checks included silence, zero settings, repeatability on Ah, source hashes, unchanged gated regions, duration, PCM readback, player files and JavaScript syntax. That historical experiment did not include browser acceptance or a real-time host test.

## Reproduction

Run after the basic third-series renders and Groups.

```powershell
.venv-research\Scripts\python.exe research\render_rattle.py
.venv-research\Scripts\python.exe research\phrase_comparison.py
```

See [vocal sources and licenses](PHRASE_MOTION.md), [CVT references](references/cvt/README.md) and [rendering code](render_rattle.py). These listening copies apply the processing above and loudness matching. CVT recordings remain separate.
