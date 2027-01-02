# Vocal roughness research

The [source-model study](VOCAL_MODEL.md) compares isolated changes and a combined 24 kHz build with 0.9.10. It includes the trace and blind listening commands.

The [authenticity plan](AUTHENTICITY_PLAN.md) starts with a direct comparison of fixed, hand-shaped and automatic accents on the same vocal.

[Voice-driven Auto](AUTO_ACCENTS.md) connects performance examples to the live control curves and tests a detector for renewed emphasis on held vowels.

## Listening tests

Use [blind trials](../docs/voice-lab.md#blind-listening-with-private-human-vocals) to compare native builds on a dry vocal. The [listening report](LISTENING_011.md) describes the separate 0.9.11 experiment.

The [phrase renderer](PHRASE_MOTION.md) and [Rattle renderer](RATTLE.md) supply the nine calibration voices for [level-matched comparisons](../CONTRIBUTING.md#listening). The offline models use future samples. The plug-in runs the [C++ processor](../src/WhiskyAndCigarsDSP.h).

## References

The [reference inventory](references/README.md) and [source list](references/SOURCES.md) cover clean vocals and rough textures, including distortion. The [EMVD comparison](references/EMVD_ANALYSIS.md) presents four clean and death-growl pairs over 27.8 seconds at −23 LUFS. Johann found the growls too extreme for a melodic voice.

The eight [CVT recordings](references/cvt/README.md) cover Creaking, Distortion, Rattle and Growl. The [listening page](../build/cvt-comparison/index.html) uses full recordings at −23 LUFS. The [analysis](references/cvt/ANALYSIS.md) motivated phase-stable harmonic movement for Rasp and weak modulation with its own rate for Growl. These are hypotheses for processing vocals.
