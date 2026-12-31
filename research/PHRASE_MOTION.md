# Third Listening Series · Automatic accents

**Addendum to the Rattle** – [Two new versions and their auditory comparison](RATTLE.md)
Complete the original variants. The figures in the following Minutes
Describe the status at that time.

[Listening page for nine voices](../build/phrase-motion/index.html) ·
[30 seconds original and automatic](../build/phrase-motion/Auto.wav) ·
[Seven timbres on the same final note](../build/phrase-motion/Textures.wav)

**My choice is the automatic from Rasp and Growl.** On the high final note
I hear the rough edge in the vowel clearly, with a free beginning and a soft ending.
In the fast changes, the automatic is sometimes too cautious.
For the airy voice, I would continue to choose the targeted hand frame.

## What is noticeable when listening

| Reception and body | Impression of the last version |
|---|---|
| EMVD 3 High, 10,5–13,9 s | The rolling comes a little after the vocal insert, the finer edge remains audible during the transition. In the end, the tone becomes clear again. |
| EMVD 11 Mid, 1–4,4 s | The two held vowels get more pressure, the separation between them remains clear. Solo-Growl sounds buzzing at times. |
| EMVD 20 Mid, 0–4,5 s | The short starting syllables remain easy to understand. When it comes to hand-holding, I like the more targeted change of strength. |
| EMVD 24 High, 0–4,5 s | When jumping up, the vowel remains recognizable. The end of the first partial phrase gets a clear rough edge. |
| EMVD 8 High, 17–27 s | Already very powerful singing. Little intervention in the fast passage, clear rubbing at the end. Here I like Rasp better than additional rattle. |
| EMVD 18 High, 0–6 s | Many short syllables. The articulation remains clear, the rattle remains almost completely out. |
| Soft voice, 3,3–6,6 s | The quiet air is preserved, the slow rattle groups sound too fluttery for me. |
| Ah, 0–2,49 s | The vibrato remains a single gesture. Rattle moves on the standing tone even more regularly than in the CVT templates. |
| EMVD 2 Low, 10,9–13,9 s | The self-reliance dominates. Because of the speaking-sounding singing, the job is for me only an additional examination. |

Creaking sits on the edges and is reserved at the high final note.
Stronger rattles pulled the tone down there too often. The second rattle option
combines the fast contacts to slower groups and moves the
Resonance components. It reminds me on the long high note more of the
CVT examples. Their extreme change of sound does not reach them. Both options
Stay separate. No CVT sound is added to the voices.

## Cross-checks and decisions

Two concealed comparisons with the previous mixture and the hand frame helped
in the voice. The excerpts were already known. For each passage I have
one mount is preferred in each case. These checks on intermediate statuses are not
independent listening test of the last version.

| Cut-off | First selection | Second selection |
|---|---|---|
| EMVD 3 High from 9.4 s | Hand-held frame | Auto |
| EMVD 11 Mid from 0 s | Hand-held frame | Previous mixture |
| EMVD 20 Mid from 0 s | Previous mixture | Hand-held frame |
| Soft voice from 3.3 s | Hand-held frame | Hand-held frame |
| Ah from 0 s | Auto | Auto |

The first draft divided the Ah into seven stages, seven level movements.
Meanwhile, an inner cut requires a sufficiently deep drop in level.
In the case of short-term octave jumps, only the segmentation is stabilized.
The automatic system prefers longer, portable vowels and leaves a weak
Syllable back before a stronger tone. The Growl sets in the first part
of the accent and then give way to the Rasp. The weighting takes into account the
Distribution of input energy. Limitation of additional energy
Works locally and throughout the take. This last change brought about
EMVD 8 High tracker match for Rattle from about 85 to 94.5%.

## Testing and limits

All 63 individual versions and both montages were over 16 kHz monocopies.
belongs. For three sections of the automatic system, an additional four seconds each
Voice with 48 kHz. Thus, the full frequency range is not over
Checked all takes. The exports are 48 kHz mono and 24 bits.
The total shots are adjusted to −26 LUFS. The highest with fourfold
Oversampling estimated single file levels is −3.89 dBTP. The montages
take over the gain of the overall shots with short apertures at the cuts.

[Measurements of the six basic versions](../build/phrase-motion/manifest.json) ·
[Additional testing of rattle groups](../build/phrase-motion/groups.json)

Depending on the voice, the automatic system achieves around 90-100% agreement within the
of 50 cents on the reliable entrance windows. The creaking decreases.
Consensus up to 65 %. The intended half-grid can estimate
Move to the sub-octave. This test does not measure perceived naturalness.
The curves on the auditory side show the control of the individual effect components.
The controls.csv files contain the values before the fixed dosage of the
Individual variants and the two courses of the automatic system in the millisecond grid.

The renderer checks digital silence, reproducible results, zero position,
independent dosage, the contiguous Ah gesture, unchanged rejected
Samples, length, finiteness, source checksums and the re-read WAVs.
The additional variant has its own level, length and checksum tests.
The player files and the JavaScript syntax have been checked. The surface
It was not accepted in the browser. Everything remains offline. The model uses
future samples, the VST3 code remained unchanged. No native host test.

## Reproduction

Run with the existing local source files and research environment from the project root.

```powershell
.venv-research\Scripts\python.exe research\render_phrase_motion.py
.venv-research\Scripts\python.exe research\rattle_groups.py
.venv-research\Scripts\python.exe research\render_rattle.py
.venv-research\Scripts\python.exe research\phrase_comparison.py
```

[Control and DSP](phrase_motion.py) · [Renderers](render_phrase_motion.py) ·
[Rattle groups](rattle_groups.py) · [Listening page](phrase_comparison.py)

The [Second series](VOCAL_MOTION.md) Provides the optional hand-holdings and
previous mixtures. Sources are the project Ah of hy96 and the soft
Voice of buggly, both CC0, as well as the provided ClearVoice recordings
from Singer 2 Low, 3 High, 11 Mid, 20 Mid, 8 High, 18 High and 24 High
[EMVD 1.0](references/EMVD_ANALYSIS.md) by Modan Tailleur, Julien Pinquier,
Laurent Millot, Corsin Vogel and Mathieu Lagrange, DOI 10.5281/zenodo.8406322,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The processing
comprise the described effects, level adjustment and sections.
The [CVT files](references/cvt/README.md) serve as listening references.
