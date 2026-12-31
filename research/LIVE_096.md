# Vocal comparison for Rasp 0.9.6

The [live engine](../src/dsp/Motion.h) adapts three ideas from the [offline experiments](physical/README.md). It uses the existing dry pitch clock, residual and vowel filters. All tests below concern a local development build.

- **Rasp** varies closure strength and width in clusters. The regular half-rate term is gone from Rasp. Growl still uses the original grain in a separate filter.
- **Creaking** uses groups of two to five pulses with occasional recovery pulses. The second closure can arrive late. Its successor partially compensates and the next group starts on the dry clock. The existing 112 ms accent limit and rearming rule still apply.
- **Rattle** uses two detuned motions against a moving threshold. A contact may miss, and the closing and reopening edges affect different bands. The added signal has a separate energy limit for each character.

Each branch limits just its own change to the input. All three use a running level estimate. The live code omits the offline multi-period guard, whole-take analysis, future vowel boundaries and pole reshaping. No additional latency is required.

## Listening and pitch

I compared selected level-matched excerpts from six human vocal takes. On the sustained Ah, Rasp sounds finer and I hear much less of a second low note. Creaking gives a brief catch and leaves the middle clear. Rattle has distinct pulses on the longer vowels. The fast flutter is softer than in 0.9.5, especially on high22. Bold is still conspicuous on the low phrase. I prefer Melodic on that voice. These were sighted comparisons. The CVT examples use different performances, so this test cannot establish equivalence to a naturally rough voice.

The 48 kHz mono inputs were the repository Ah, Soft and Freestyle from [the recording manifest](physical/sources.json), and local clean EMVD takes low9, mid14 and high22. Each plug-in ran in the native Windows x64 host with 127-sample blocks and 96 samples of compensated latency. The two versions were compared over 85.31 seconds. The audition copies were normalized to −28 LUFS per file. Measurements used the raw renders.

| Effect | 0.9.5 full | 0.9.6 full | 0.9.5 matched | 0.9.6 matched | Longest octave-low run at full depth, old → new |
|---|---:|---:|---:|---:|---:|
| Rasp | 74.57% | 99.72% | 89.09% | 99.72% | 2,660 → 10 ms |
| Creaking | 84.95% | 99.79% | 95.36% | 99.79% | 1,085 → 45 ms |
| Rattle Melodic | 93.76% | 99.92% | 93.76% | 99.94% | 1,775 → 0 ms |
| Rattle Bold | 92.48% | 99.69% | 92.61% | 99.72% | 1,865 → 0 ms |

The percentages count 13,392 dry voiced frames pooled across takes. Praat autocorrelation used 5 ms spacing, 68–820 Hz search and dry strength above 0.70. Missing estimates count as disagreement. Agreement means within 50 cents of the dry estimate. A tracker can follow a real subharmonic even if a listener still hears the note.

Full means 100% on one effect with other effects off. For each matched pair, divide each output by its least-squares dry gain, subtract the dry signal and scale the larger residual down to the smaller RMS before adding the dry signal back. This checks for improvement at comparable added energy. Perceived intensity can differ. At full depth the average residual fell from 35.1% to 25.8% of dry RMS for Rasp and 12.0% to 8.7% for Creaking. It rose from 11.1% to 13.2% for Melodic and 16.2% to 18.8% for Bold.

Solo Growl matched 0.9.5 sample for sample across the six full takes. A blend containing a revised effect will sound different. The [signal test](../tests/check_vst.py) uses the recorded Ah to check both texture strength and excessive two-cycle repetition without requiring the private material.

## Verification

The native x64 CTest suite, native VST3 signal tests, Pedalboard signal tests and 47 Steinberg validator tests passed. The signal suites include 44.1, 48 and 96 kHz. The local offline timing check reported zero allocations and no DSP overruns in 7,500 blocks. Windows ARM64 and Arm64EC were cross-compiled. Native Arm, macOS, Cubase and sustained ASIO runs are outstanding for this build.
