# Compare two Whisky and Cigars builds

Use Python with NumPy, SciPy, Pedalboard, FFmpeg on PATH and two different VST3 builds matching the host architecture. Use dry recordings with at least 400 ms of measurable audio.

```sh
python examples/compare.py build-old/bin/whisky-and-cigars.vst3 build-new/bin/whisky-and-cigars.vst3 comparison.wav examples/input/ahh.wav --percent 50
```

FFmpeg decodes to mono at 48 kHz and measures integrated loudness and true peak. The script applies a constant gain per take and a shared reduction if needed for 1 dB of true peak headroom. It prints timestamps, input loudness and gain and exports 16-bit mono PCM. At 100% it omits the duplicate final pass.

## Recording

[ahh.wav](input/ahh.wav) by hy96 comes from the public HQ preview of [Freesound 48171](https://freesound.org/people/hy96/sounds/48171/) under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The input was decoded to PCM at 48 kHz.
