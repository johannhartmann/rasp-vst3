# Second listening series – Rasp and melodic Growl

[30 seconds before and after](../build/vocal-motion/Before-After.wav) ·
[Listening page with all frames](../build/vocal-motion/index.html) ·
[Controller courses](../build/vocal-motion/accents.json)

**My choice as an assistant is the targeted accents.** Best
I succeeded in finishing the high note. The tone remains free at first, gets in
Open vowel first a deeper roll and then a brighter, grainy edge.
The line remains comprehensible to the end. In the case of continuous
Almost every syllable carries the same coloration. That sounds less to me.
Like a sung decision.

| Start original / edited | Position and auditory impression |
|---|---|
| 0 / 5 s | EMVD 3 High from 9.65 s. The rolling begins in the long note, the voice detaches itself in the end again. For me, the best approach to the change in the CVT growls. |
| 10 / 15 s | EMVD 11 Mid from 0.05 s. First a grainy edge, then a deeper accent on the second held syllable. The second place sounds a bit buzzing for me with a full Growl dosage. |
| 20 / 25 s | EMVD 20 Mid from 0.05 s. Short sharpness at the end of the first line, significantly less intervention on the fast syllables. |

The 4.5 s cutouts take over the constant gain of the complete
Recordings. Each ends with a short aperture and a half-second rest.
All six accent frames use manually chosen time windows and two
independent controls. The files `blend.wav` Show the automatic control
with constant control values of 0,61 Rasp and 0,48 Growl. These are linear
Factors of the research model, no percentages of the VST3.

## What the Iterations Changed

1. Direct modulation of the vowel made the effect audible, produced a humming at the Ah.
2. Shifting and modulation of the LPC residual linked roughness more closely to the formants. Large time shifts sounded hollow.
3. Smaller shifts and a weighting for local vowel strength helped the quiet voice.
4. Shorter irregular movements resulted in a brighter grain. Rattle used partly by chance in the middle of the word.
5. Construction within voiceful regions left the beginning free. Individual impulses had too high peaks.
6. A smoothed level limit only on the effect portion controlled these peaks. Creaking drew some long vowels too often in the suboctave.
7. Fewer half-grids on the Rasp, more variable roles, creaking on the edges and time-limited rattle groups separated the sounds more clearly.
8. Manually drawn accents on all six voices. The timing makes the biggest musical difference for me.

For the final variant, I have the concealed hearing first
Positions noted by Original, Rasp and Growl. Each of four sections in
random order, the combination was the fourth possibility.

| Voice | Actual order | Estimated Original / Rasp / Growl |
|---|---|---|
| Mid-11 | Growl, Original, Rasp, Mixture | 2 / 3 / 1 |
| Mid 20 | Original, Rasp, Growl, Mixture | 1 / 2 / 3 |
| High | Original, Growl, Rasp, Mixture | 1 / 3 / 2 |
| Smooth | Original, Growl, Rasp, Mixture | 1 / 4 / 2 |
| Ah | Mixture, Growl, Rasp, Original | 4 / 3 / 2 |

I recognized the five originals. The soft voice was confused
I rasp and mixture. A passage with known sections is not
independent listening test. The deep EMVD phrase is already dry for me
Speaking close and rough for a primary melody comparison. On held Ah
The Growl sounds even more regular than the sung CVT example. Creaking
Rattle remains an experimental accent. The rattle strokes are for
I am even less variable than in the stronger CVT passages.

## Signal chain and test

The original path is preserved. The model shifts and weights the
Excitation of the voice after inverse filtering. The local LPC filters
The resonances again. A bright part of the same voice and the
processed excitation are admixed in metered form. The controls control separate
Difference signals. Random curves with a fixed starting value only change the
Control. No CVT audio is mixed into the vocals.

All 36 individual versions and six accent versions were displayed on −26 LUFS.
adjusted and re-measured according to PCM24 export. The previous series was
−23 LUFS. For a direct comparison of the series lower the older one by 3 dB.
Heard the full voices about 16 kHz monocopies, exports
are present in 48 kHz mono. The range above 8 kHz is soundlessly unchecked.

[Measurements and checksums](../build/vocal-motion/manifest.json) ·
[First three partials](../build/vocal-motion/partials.json).
On the automatic mix, the tracker agrees in about 94-98% of the
Reliable entrance window within 50 cents. In the case of Creaking
The agreement on the soft voice falls below 61%. The additional
Test measures the energy at the dry root and its next two
Multiples in 50 ms windows, weighted with a Hann window. Only reliable
Count windows above 1% of the maximum dry three-part clay energy.
When mixing, the median sum per voice decreases by around 0.4-1.2 dB.
The measurements refer to the fixed settings. They decide
Neither the perceived note nor the naturalness.

The renderer additionally checks silence, odd sample number, zero position,
Reproducibility, unchanged rejected areas, independent
Summation, a neutral LPC run and the source checksums. The
Procedure needs future samples. The real-time path is unchanged.
There was no native build or VST3 host test.

## Reproduction

Using local sources and the existing research environment from the project strain.

```powershell
.venv-research\Scripts\python.exe research\render_vocal_motion.py
.venv-research\Scripts\python.exe research\check_motion.py
.venv-research\Scripts\python.exe research\motion_comparison.py
```

[Model](vocal_motion.py) · [Render and tests](render_vocal_motion.py) ·
[Accent automation](motion_accents.py) · [Partial pitch test](check_motion.py) ·
[Listening page](motion_comparison.py)

Sources are the project vowel of hy96 and the soft recording of buggly
(both CC0), [Source list](references/README.md)), to which the provided
ClearVoice recordings of Singer 2 Low, 3 High, 11 Mid and 20 Mid
[EMVD 1.0](references/EMVD_ANALYSIS.md) by Modan Tailleur, Julien Pinquier,
Laurent Millot, Corsin Vogel and Mathieu Lagrange, DOI 10.5281/zenodo.8406322,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Processing
comprise the effects described here, loudness adjustment and cutouts.
The [CVT recordings](references/cvt/README.md) They are used exclusively as listening references.
