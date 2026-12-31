# Reference vocals for listening tests

The [phrase renderer](render_phrase_motion.py) prepares nine dry takes and level-matched effect references at −26 LUFS. The [Rattle renderer](render_rattle.py) uses the same takes and control curves for Melodic and Striking. The files stay under `build/phrase-motion/`.

## Reproduction

Run from the repository root with the original [local recordings](references/README.md) available.

```powershell
python -m pip install -r research/requirements-analysis.txt
python research/render_phrase_motion.py
python research/render_rattle.py
```

The first command after installation writes each take's WAV files, millisecond control curves in `controls.csv` and a shared `manifest.json`. The second adds `melodic.wav`, `bold.wav` (Striking) and `rattle.json`. Both renderers check source hashes, silence, repeatability, peak levels and WAV readback. Run the [listening tests](../CONTRIBUTING.md#listening) to compare the built VST3 with these references.

## Listening cues

On the high final note of EMVD 3, listen for a rough edge in the vowel with a free beginning and a soft ending. Check whether Auto misses fast changes or overemphasizes vibrato. The sustained Ah should remain a single gesture. Try [manual accents](motion_accents.py) on the airy voice and compare the [two Rattle settings](RATTLE.md).

## Sources

The [project Ah](../examples/README.md) by hy96 and the [soft voice](references/README.md) by buggly are CC0. The seven ClearVoice phrases come from singers 2 Low, 3 High, 11 Mid, 20 Mid, 8 High, 18 High and 24 High in [EMVD 1.0](references/EMVD_ANALYSIS.md) by Modan Tailleur, Julien Pinquier,
Laurent Millot, Corsin Vogel and Mathieu Lagrange, DOI 10.5281/zenodo.8406322,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Processing includes the effects and loudness matching.
The [CVT files](references/cvt/README.md) serve as listening references.
