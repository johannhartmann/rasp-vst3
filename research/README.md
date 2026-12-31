# Vocal roughness research

The [source-model study](VOCAL_MODEL.md) compares isolated changes and a combined 24 kHz build with 0.9.10. It includes the trace and blind listening commands.

The [authenticity plan](AUTHENTICITY_PLAN.md) starts with a direct comparison of fixed, hand-shaped and automatic accents on the same vocal.

[Voice-driven Auto](AUTO_ACCENTS.md) connects performance examples to the live control curves and tests a detector for renewed emphasis on held vowels.

The [offline physical-model experiments](physical/README.md) separate Rasp and Growl and add pulsed Creaking and grouped Rattle. The listening page compares the previous and new versions on six level-matched recordings. The tests use the included Ah vowel. You can also render your own vocal tracks.

The target is a rough edge that preserves pitch and vowel identity. All reference voices are human singers. These are historical offline studies. The [implementation plan](../concept.md) describes the live plug-in. Listening pages under `build/` require local renders.

| Study | Material | Listening page |
|---|---|---|
| [Rattle](RATTLE.md) | Melodic and Bold compared with the earlier grouped version | [60-second comparison](../build/phrase-motion/Rattle-AB.wav) |
| [Phrase motion](PHRASE_MOTION.md) | Automatic accents across nine voices | [Control curves and A/B](../build/phrase-motion/index.html) |
| [Vocal motion](VOCAL_MOTION.md) | Manual accents and automatic control on six voices | [Audio](../build/vocal-motion/index.html) |
| [CVT experiments](CVT_EXPERIMENTS.md) | 36 settings on four takes at −23 LUFS with separate Rasp, Growl, Creaking, Rattle and envelope variants | [A/B](../build/cvt-experiments/index.html) and [listening notes](CVT_LISTENING_NOTES.md) |

## References

The [reference inventory](references/README.md) and [source list](references/SOURCES.md) cover clean vocals and rough textures, including distortion. The [EMVD comparison](references/EMVD_ANALYSIS.md) presents four clean and death-growl pairs over 27.8 seconds at −23 LUFS. Johann found the growls too extreme for a melodic voice.

The eight [CVT recordings](references/cvt/README.md) cover Creaking, Distortion, Rattle and Growl. The [listening page](../build/cvt-comparison/index.html) uses full recordings at −23 LUFS. The [analysis](references/cvt/ANALYSIS.md) motivated phase-stable harmonic movement for Rasp and weak modulation with its own rate for Growl. These are hypotheses for processing vocals.

## The sustained Ah

The [full-band comparison](listening/throat-riot-Ah-Full-Edge.wav) contains three versions of the same 2.49325 s vowel, 48 kHz mono at about −16.52 LUFS.

| Start | Treatment | Listening question |
|---|---|---|
| 0.00000 s | Identical to the second Ah in the low-grain comparison | How much of the low edge survives in the full voice? |
| 2.71325 s | Stronger energy redistribution between the first three partials | Does this movement carry through the vowel? |
| 5.42650 s | The same movement also controls the relative levels of H4–H9 | Does the edge belong to the voice without growling or sounding electrical? |

### Earlier results

- [Diagnostic at 50%](listening/throat-riot-Diagnostic-Ah-50.wav). Variant C at 5.43 s was preferred but still sounded electrical. Random pulse displacement caused cancellations near 3 kHz. In 97 of 459 windows, 2.5–3.5 kHz lost more than 6 dB relative to dry. Removing the displacement reduced that count to zero.
- [Vocal texture](listening/throat-riot-Ah-Vocal-Texture.wav). Take 4 at 8.14 s accentuates existing differences between adjacent pulses at the same phase. The artifact decreased, but the desired rasp was still missing.
- [Edge and body](listening/throat-riot-Ah-Edge-and-Body.wav). Take 3 at 5.43 s sounded fuller. Johann heard mainly warmth in the lows.
- [Low grain](listening/throat-riot-Ah-Low-Grain.wav). Johann heard the desired rough edge in the isolated lows of take 4 at 8.14 s. It was harder to hear in the corresponding full-band take 2 at 2.71 s.

## Reproduction

The original environment used Python 3.12 and FFmpeg 7.1.6 with `loudnorm` on PATH.

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python research/render.py --out build/research --verify
```

The renderer starts from [ahh.wav](../examples/input/ahh.wav) by hy96, [CC0](../examples/README.md). It recreates the last two comparisons and checks these and the earlier stages against stored PCM16 audio, allowing one quantization step. The stored WAVs serve only as references.

[body.py](body.py) builds the warm full voice. [grain.py](grain.py) redistributes energy among low partials while retaining phase. Changes in their relative levels also control adjacent harmonics. Constraints on mean partial energy and short-term group energy limit overall loudness movement.

On this single vowel around 167 Hz, added H4–H8 movement followed low grain in the 18–55 Hz band with cross-validated R² of 0.83. Their average power changed by −0.03 dB from take 1. This measures coupling. Naturalness requires listening to level-matched versions on sung phrases with consonants, pitch changes and different registers. The offline filters use future samples, vowel-specific assumptions and whole-take energy matching. The [live DSP](../src/ThroatRiotDSP.h) needs causal tracking and sliding energy estimates.
