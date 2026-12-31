# CVT-informed offline test series

[Listening page with A/B switching](../build/cvt-experiments/index.html) ·
[Parameters, origin, checksums and measurements](../build/cvt-experiments/manifest.json) ·
[Measurement table](../build/cvt-experiments/measurements.csv)

The proposed series of tests is implemented: **36 settings on four
human starting takes**, plus two historical Ah comparisons.
This results in 146 individual listening files and four entry montages. Non-synthetic
Voice, no language example and no externally retrieved audio were used for this.
The control oscillators control only existing vocal material.

The real-time DSP and VST3 parameters have not been changed. These experiments
serve for the listening decision before the porting. The [Assistant’s listening notes](CVT_LISTENING_NOTES.md)
evaluates the 146 individual files and the four montages. The names of the
Models are working hypotheses for the respective CVT voice techniques.

## Entry

On the listening side, first choose the familiar Ah and then the same
Compare variations on the phrases. The entry-level assembly each contains:
the full take in this order, with 0.65 s pause:

1. Original.
2. Rasp 2 dB, movement 15–50 Hz, H1–H3 protected.
3. Rasp 4 dB with slight movement also low pitch level, 15–50 Hz.
4. Growl, own rate 85 Hz, depth 0.15.
5. Creaking accents, depth 0.16.
6. Rattle groups, depth 0.24.
7. Rasp from variant 2 plus Growl from variant 4.

The A/B selection offers all settings. The switch buttons take over the
reproduction position. Hidden pairings are made from a small pre-selection
formed; the assignment can be revealed. Reviews can be done locally in the browser
stored and exported as JSON. The preset valuation figures
are neutral input specifications, not results of a listening test. There was no
Rating for the user entered.

Four criteria separately assess: melodies, togetherness of the
Roughness with voice, consonant comprehensibility and strength of roughness.
The strongest version does not have to be the most suitable. The Natural CVT Takes
are integrated as separate reference players without interfering in the renders.

## Material

| Take | Origin | Use |
| --- | --- | --- |
| Known Ah | `examples/input/ahh.wav`, hy96, CC0 | Hold project vocal; follow-up to previous listening decisions. |
| EMVD 2 / Low / Lyrics | `Singer2_ClearVoice_Low_lyrics.wav`, EMVD 1.0, Author rank 2, CC BY 4.0 | Deep human vocal phrase with consonants. |
| EMVD 3 / High / lyrics | `Singer3_ClearVoice_High_lyrics.wav`, EMVD 1.0, Author rank 2, CC BY 4.0 | Higher register and alternating pitch course. |
| Female vocal phrase | `clean_female_soft_melody.mp3`, buggly, CC0 | Soft voice; according to the source sung free syllables, mobile phone recording. |

Files complete, mono, 48 kHz. No transposition, no supplemented notes
and no changes in phrase length. The classification as clean singing follows
the source metadata. The deep EMVD phrase already sounds rough and partly speakable.
Space and recording processing
The mobile phone recording limit the comparison with studio material. Complete
Guarantees of origin shall be: [references/README.md](references/README.md),
[references/EMVD_ANALYSIS.md](references/EMVD_ANALYSIS.md) and
[../examples/README.md](../examples/README.md).

Only the Ah adds two historical references: the second complete
Take off `throat-riot-Ah-Low-Grain.wav` and the fourth Ah-Take (VST3 0.2.0 at 100%)
from `throat-riot-0.1-vs-0.2.wav`. Both of these are documented by the
Sample length and pause. The following spoken part of the old
Comparison file is not used. These references contain earlier
Edits and are not isolated one-parameter variants of the new model.

## Experimental matrix

| Group | Settings |
| --- | --- |
| Original | Unchanged input; only the audio copy gets constant gain. |
| Rasp | 1 / 2 / 4 dB before energy balancing; movement bands 15–50 / 15–90 Hz; H4–H9 modified, H1–H3 protected or additionally small deep grain. |
| Rasp for soft voices | 2 / 4 dB, both movement bands; even low partial pitch levels may move easily. Four variants. |
| Growl | Rate f₀/3, 60 Hz, 85 Hz, tracked 50–110 Hz or soft coupled; depth 0.15 / 0.30 each. Ten variants. |
| Creaking | Two-cycle contrast on automatically selected accents; depth 0.08/0.16. |
| Rattle | Irregular modulation groups; depth 0.12 / 0.24. |
| Combination | Rasp 2 dB / 15–50 Hz, H1–H3 protected, plus Growl 85 Hz at 0.15 / 0.30. |
| Deployment | The same weak combination with build/end 15/100, 30/40 and 30/100 ms; 15/40 ms is the basic variant. |

Rasp and Growl are separate parameters in the research model. The combination
is the sum of their differences to the original, no fading from a model
into the other. Separate meterability has been tested numerically. This is still
no change in the controls visible in a DAW.

## Signal processing

The analysis works on a 24 kHz copy. The original passes through at 48 kHz;
Only the difference is extrapolated and added. Zero position remains before
Loudness balancing sample identical. The calculation uses pre- and post-run
from the file and is intentionally not yet causal.

The pitch estimation uses normalized autocorrelation with several
Candidates, 64 ms windows, 8 ms step and a continuity assessment. It
is carried out exclusively at the untreated entrance. A filling over
unreliable positions only keep the analysis phase continuous; there the
Effect withdrawn. The former fixed limit of 130–200 Hz is not applicable.
Octave errors are still possible. The tracker is not a physiological sensor.

For Rasp, complex partial envelope curves are demodulated from the input. Their
the original complex phase is retained in the addition of the difference;
There is no additional random pulse time offset. Movements of the relative
Partial energy controls complementary groups in H4–H9. A momentary
Energy balancing keeps the total energy of this group constant. When connected
low grain is a small additional contrast of 0,8 dB in H1–H3.
their own energy balance. This is a new, cautious variant and no
exact repetition of the previously preferred Ah render; this is available separately.

In the very soft voice, H4–H9 has little energy. A mere redistribution can
There is hardly any audible roughness. The additional variant therefore changes
H1–H9 with reduced weighting of the deep partials (H1: factor 0.30) and equals
Slowly over 80 ms. This also makes it easy for a common
amplitude movement is possible. This variant protects the phase of the root note,
but expressly not its unchanged level.

The envelope bandwidths depend on the lower pitch range of the
each take, about 0.28·f₀ for the partial bank and 0.44·f₀ for the
Control movement, with limits. Therefore, deep, quiet voices contain in the
15–90 Hz attempt does not necessarily involve much additional movement above 50 Hz.
A small difference between these variants is a possible finding,
There is no reason to add artificial noise.

Growl, Creaking and Rattle modulate an LPC residual, which is subsequently modulated by
the estimated formant shell is resynthesized. LPC order 18, stabilized
Coefficients, 32 ms window and 8 ms step; overlapping differential segments
are added with Hann weights. It will not have its own deep audio pulse
admixed. A filter concentricity checks that analysis and synthesis without modulation
reproduce the respective segment.

The tracked Growl rate is a smoothed variant limited to 50-110 Hz
from f₀/4. The soft-coupled variant pulls this rate weakly to nearby
integer ratios with continuous weights and further smoothing.
These are acoustic experimental models, not an estimate of an actual
supraglottic natural frequency.

Creaking accents are generated at suitable level peaks of the voice input.
scheduled. They are not manually marked linguistic emphasises. Rattle
uses reproducible groups of about 45–130 ms, variable depth and a
smoothed rate between about 55 and 95 Hz. The random process controls
Parameter, it does not generate added audio noise.

The voice release has the investigated set-up/end times.
In the case of an uncertain or unvoiced entrance, a faster
withdrawal. This takes precedence over the longer artistic release values.
Consonant comprehension must still be heard.

## Testing and limits

The completed run contains 146 individual files and four montages.
The highest True Peak measured is −1.82 dBTP. The maximum deviation
of the LPC round trip is about 1.4·10⁻¹⁶. All estimated filter poles are
within the unit circle. For all five Growl rate models with depth
0.15 the tracker on all four takes in all as reliable
Scored entrance windows within 50 cents. This is the reason for the
weak depth in the entry round, but does not replace a listening test.
[Saved test results](cvt_experiment_checks.json).

The renderer checks digital silence for all 36 settings, identical
Dry passage, linear independent Growl dosage, additive combination,
stable LPC poles, filter circulatory, finite samples, same length and actually
existing signal change on human singing. He reads every PCM24 export
re-in and check quantization, −23 LUFS (tolerance 0.03 LU), at least
1 dB estimated true peak reserve at four-fold oversampling and unchanged
Source checksums. No limiter or compressor is used for level balancing.

The output is additionally independent of the input with the same tracker
analysed. The match is measured within 50 cents on the
reliable entrance windows, including a separate indication of the
initial cover. This is a warning instrument, not a confirmation of the heard
Melody. Particularly stronger Growl settings can put the tracker on a
Draw slower repetition. They remain as marked border comparisons
in the full matrix; the entry round uses Growl depth 0.15.

The HTML file remains completely local and does not require a web service. One
visual browsing acceptance has been approved by the browser security policy for
`file:`-URLs blocked. JavaScript syntax, links and media files
directly checked. Native CTest/VST3 host tests have been performed for these pure Python
Test series not claimed as passed: The plug-in code is unchanged,
there is no existing native build here; CMake and a C++ compiler were
Not available in the search path. Before later porting continue to apply
The tests shall be made from: `AGENTS.md`.

## Reproduction

From the project master with the existing local source files and packages
`research/requirements-analysis.txt`:

```powershell
.venv-research\Scripts\python.exe research\render_cvt_experiments.py
```

[cvt_experiments.py](cvt_experiments.py) contains the research DSP,
[render_cvt_experiments.py](render_cvt_experiments.py) the experimental matrix,
Exports, exams and listening side. Sources and derived audio files are
Not included in Git. Versions, parameters and code checksums are in
Manifest. The preferred sound only after the human listening decision in
Adopt the real-time path; phase, consonant release, buffer limits, and
reported latency must be implemented and verified separately.
