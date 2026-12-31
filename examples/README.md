# Listening to Rasp

[Rasp 0.1 vs 0.2](throat-riot-0.1-vs-0.2.wav) uses the same sustained human vowel for each pass. Compare both versions at 50%, then listen for a second pulse at 100%.

| Take | Dry | 0.1.0 at 50% | 0.2.0 at 50% | 0.2.0 at 100% |
|---|---:|---:|---:|---:|
| Ah | 0.00 s | 2.71 s | 5.43 s | 8.14 s |

The gain corrections at 50% were +0.11 dB for 0.1.0 and −1.55 dB for 0.2.0. Listen for a low second note. A sustained vowel alone cannot establish how natural a soul rasp sounds across a phrase.

The [prototype comparison](throat-riot-Listening-Comparison.wav) plays the same voice at 0%, 50% and 100% in version 0.1.0. Both files retain the original vocal samples and omit the former spoken-word section.

## Recreate the comparison

Use Python with NumPy, SciPy, Pedalboard, FFmpeg on PATH and two different VST3 builds matching the host architecture. Use dry recordings with at least 400 ms of measurable audio.

```sh
python examples/compare.py build-old/bin/throat-riot.vst3 build-new/bin/throat-riot.vst3 comparison.wav examples/input/ahh.wav --percent 50
```

FFmpeg decodes to mono at 48 kHz and measures integrated loudness and true peak. The script applies a constant gain per take and a shared reduction if needed for 1 dB of true peak headroom. It prints timestamps, input loudness and gain and exports 16-bit mono PCM. At 100% it omits the duplicate final pass.

## Recording

[ahh.wav](input/ahh.wav) by hy96 comes from the public HQ preview of [Freesound 48171](https://freesound.org/people/hy96/sounds/48171/) under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The input was decoded to PCM at 48 kHz.
