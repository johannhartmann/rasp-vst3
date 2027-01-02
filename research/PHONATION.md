# Coupled phonation experiment

The default plug-in and the earlier wide model remain available unchanged. The new build uses the same plug-in ID, so keep it outside normal scan paths during comparisons. The offline probe and the opt-in VST3 share `Model::phonation()`.

## What we measured

We used the [Traser et al. raw data, version 1](https://doi.org/10.6084/m9.figshare.29510946.v1) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [2025 study](https://pmc.ncbi.nlm.nih.gov/articles/PMC12344453/) describes the synchronized high-speed images, inverse electroglottogram and microphone. The scripts compute new measurements. The original files stay local.

```sh
python research/check_phonation.py build/rsif20250086_si_002.zip build/phonation-measurements.csv
```

The ZIP has a copy of each full glide under both note names. We used one per effect. Each row covers 250 ms, starting at 0.25 s with no overlap. We compared the shared microphone envelope rate at 32–103 Hz with two peaks in the supraglottic area trace, one in the same range and one at 30–550 Hz. Zero padding gives a 1 Hz search grid. The underlying window resolves much less detail. The contact-guided microphone column searches near the EGG peak and cannot independently validate perceived pitch.

| Gesture | Observation |
|---|---|
| Growl | In all 11 windows starting at 0.50–3.00 s the slow peaks agreed within one grid bin. At 1.00–1.50 s the strongest area peak was near twice that rate. The first window at 0.25 s was a mismatch. |
| Rattle | The strongest area peak and microphone envelope matched within one bin in all nine windows. The contact peak rose from 304 to 472 Hz while the envelope moved from 83 to 69 Hz. |
| Distortion | From 1.00 to 3.00 s the strongest area peak tracked contact around 213–276 Hz. Restricting the search to slow motion often returned a band edge. |

These are three gestures by one singer. No sung Creaking was calibrated from this set. We use Distortion as a comparison for Rasp. Neither label uniquely identifies tissue from audio alone.

## What changed

* **Growl** adds two resonances around the upper vowel to the earlier balance experiment. Their spacing and damping respond to effort and confidence. The clock briefly pulls towards a nearby ratio after bends and avoids strong two-to-one locking. A [single-singer MRI study](https://pubmed.ncbi.nlm.nih.gov/42627765/) motivated testing the 2–4 kHz region.
* **Rattle** lets two contacts separate during a bend and return under damping. Opening accents follow note changes. A weak first resonance contributes when it already lies near twice the lead frequency.
* **Rasp** uses a bounded estimate of flow against a narrowing to reduce the following closure and vary excitation timing. This is a signal model inspired by [ventricular fold dynamics](https://pubmed.ncbi.nlm.nih.gov/24687091/). It cannot reconstruct actual pressure from a microphone.
* **Creaking** averages corresponding samples in two successive voice cycles and briefly attenuates the upper part of that vowel. Drive and voicing govern the spacing of the catches. Recovery takes more cycles at higher pitches. The [singer EGG study](https://pubmed.ncbi.nlm.nih.gov/34972633/) and [pulse register imaging](https://pubmed.ncbi.nlm.nih.gov/6725780/) motivated the contact experiments.

## Reproduce the comparison

```sh
cmake -S . -B build/phonation -G Ninja -DCMAKE_BUILD_TYPE=Release -DWHISKY_AND_CIGARS_PHONATION=ON -DBUILD_TESTING=ON
cmake --build build/phonation --target all whisky-and-cigars-probe
ctest --test-dir build/phonation --output-on-failure
python research/vocal_probe.py build/phonation/whisky-and-cigars-probe.exe examples/input/ahh.wav --variant candidate --variant physics --rasp 75 --growl 75 --creaking 75 --rattle 75 --pulse-at 0.75 --out build/phonation-check
```

Use the executable without the suffix on Unix. The probe expects mono 48 kHz WAVs. The individual variants are `feedback`, `doublet`, `split`, `alignment`, `cluster`, `fixed` and `landing`. Compare the Growl variants with `balance`. The fixed filter controls centre frequency and spacing. It does not guarantee identical average brightness.

## Creaking revision after pass 5

A short comparison at 75% favoured the earlier candidate for Rasp and Creaking and the experiment for Growl and Melodic Rattle. Each control had only one pair. Creaking still sounded like noise detached from the vowel. The revised `doublet` and `physics` variants use the two-cycle vowel signal described above in place of sharp changes to the prediction residual.

On four 4.2 s excerpts at 75%, the fraction of effect energy above 4 kHz fell by 8.6–12.9 dB compared with `candidate`. The effect here is the aligned output minus the input, before listening gain. On the original listening excerpt its level relative to the input went from −18.76 to −18.59 dB. The energy-weighted cosine similarity of the effect and input magnitude spectra rose from 0.56–0.68 to 0.88–0.92 across the four excerpts (48 kHz, 1536-sample Hann window, 240-sample hop). These measurements test spectral coupling. They cannot establish naturalness.

The revised probe produced 48 renders across six voices, two input levels, Creaking at 75% and 100% and two blends. The screen detected no clipped samples or isolated spikes. The maximum true peak was −1.01 dBTP and the longest pitch warning overlapping changed audio was 40 ms.

### High-pass comparison

The two-cycle version still sounded distorted on some vowels. I auditioned first-order high-pass filters at 130, 260 and 500 Hz on the isolated effect. At 500 Hz the accent lost too much body. The first filtered version reused the 260 Hz coefficient with independent filter memory after the Creaking level limit and before its accent gate. Increasing the alternating pulse depth at the same time raised the double-period count on the sung Ah to 38 of 245 frames, so I dropped that change.

On the same four excerpts the 260 Hz filter reduced the effect energy below 150 Hz by 6.1–8.5 dB and the total effect energy by 1.6–2.6 dB. The loudness-matched A/B therefore also compares slightly different accent strengths. On the Ah at full depth, 17 of 245 frames showed a double period, with a longest run of 40 ms. Repeating the 48-render screen gave the same peak, longest warning and zero detected clips or spikes.

### Short catches without saturation

The listener preferred the filtered version on the short excerpt but still heard distortion. The next revision removed the slope emphasis over 6.5% of a cycle. The 260 Hz high-pass now runs on the averaged vowel before modulation. Each catch attenuates this band for a few cycles. Its contribution bypasses the shared saturator and retains the layer gain and full-rate peak protection. The dry path and other controls are unchanged.

At 75% on the same excerpt, the isolated effect level fell by 0.6 dB overall and by 3.7 dB above 3 kHz relative to the filtered version. It also became quieter on the low voice by 3.2 dB overall. On the full-depth Ah, one frame out of 245 showed a double period. The 48-render screen found no clipped samples or isolated spikes, a maximum peak of −1.24 dBTP and a longest pitch warning of 40 ms overlapping changed audio. These checks do not determine whether the effect sounds like the CVT examples.

### Creaking at voice boundaries

The two-cycle path could replay part of a previous vowel after a cut. A short counter now checks for an input drop relative to recent voice power within the existing lookahead. Local periodicity, the smoothed voicing estimate and the level relative to the phrase also control the accent throughout its duration. The fast mute stays independent of the slower trigger so a fading note cannot rearm the trigger just by dropping below the threshold.

The native Windows x64 VST3 returned the unmodified input from the first sample after the test vowel stopped, both for silence and for quiet noise at 44.1, 48 and 96 kHz. A regression test covers these cuts in the DSP. On the listening excerpt, the previous short catch at 345 ms disappeared. The transient at 2.69 s was also present in the dry recording, with zero effect contribution. All comparisons use the original input. The six-voice screen found no clipped samples or isolated spikes across 48 renders. The highest true peak was −1.85 dBTP and the longest pitch warning overlapping changed audio was 40 ms.

## Development listening before the Creaking revision

The target was an audible, identifiable texture that still sounded like the singer. I listened to the male and female CVT examples, the pitch holds and sung phrases. The tests below use previously heard voices. I was the only listener.

1. A small change to contact timing left Creaking and Rattle difficult to distinguish on words. I also compared five Growl variants on two sung phrases. Neither the fixed nor the moving upper resonances won consistently.
2. Stronger paired openings, a 68 Hz free rate and stronger Rattle groups made the soft attacks more obvious. The textures were still easily confused.
3. I tried deeper interruptions, more low vowel modulation and extra grain. A held 166.7 Hz vowel produced a sustained 83.4 Hz tracker result at full Growl. A low buzz was audible. I rejected this version.
4. Returning to a 55 Hz free rate and reducing the two-to-one pull restored the 166.7 Hz estimate. The high Rattle example still sounded too even. The pitch tracker reported 121 Hz rather than 241 Hz for 2.66 s. Its largest spectral peaks stayed near 241, 482 and 723 Hz in both recordings.
5. Restricting the strongest strikes to changing notes reduced the longest warning on that take to 20 ms for Melodic and 100 ms for Striking. This is the selected experiment.
6. Further reducing the next Rasp aperture excursion from the pressure estimate increased the warning on that high phrase from 30 to 770 ms. I removed this additional path. Pressure still changes excitation amplitude and timing.

### Can I identify the effect?

I shuffled Rasp, Growl, Creaking, Melodic Rattle, dry and one repeated effect for each of four phrases, then recorded my labels before reading each key. Depth was 75%, Auto off. Clips were loudness matched and presented as audio. I identified 6/24 in pass 2, 4/24 in pass 3 and 7/24 in pass 5, counting repeats. The last session used longer excerpts, partially different material and a 16 kHz listening copy. The counts are diagnostic only. They are too low to support an authenticity score of 9/10.

### Blind comparison with the previous candidate

I also heard all 24 trials of a separate comparison. Four voices each supplied five texture pairs at 75% including both Rattle characters. Two extra trials repeated a pair and two presented identical sides. The listener page uses level-matched 48 kHz audio. I heard 16 kHz copies of the six-second excerpts, dry then A then B. Both the probe and the final VST3 keep their original processing rates.

| Effect | Prior median | Experiment median | Correct label out of four |
|---|---:|---:|---:|
| Rasp | 6 | 6 | 1 |
| Growl | 5 | 5.5 | 0 |
| Creaking | 6 | 6 | 2 |
| Rattle Melodic | 5 | 5.5 | 1 |
| Rattle Striking | 5 | 5 | 1 |

I preferred a side on **both identical pairs**. I repeated both preferences but neither label. These raw medians do not establish an improvement. Only four original pairs passed identification and equal perceived strength together, and I tied all four. An independent listening panel and previously unheard voices are the remaining acceptance checks. Repeatedly fitting to these judgments could reward an artifact or a level difference.

### Technical screen for pass 5

The 48 kHz offline probe rendered six human takes at input level and with peaks normalized to −3 dBFS. At each level I tested each effect alone at 100%, both Rattle characters, all four together at 100% and a 66/41/68/43 blend with Striking and Auto at 100%. The 84 outputs had zero clipped samples and no isolated spikes detected by `voice_sweep.screen`. Maximum true peak was −1.01 dBTP. The longest contiguous pitch warning overlapping changed audio was 40 ms for Rasp, 120 ms for Growl, 250 ms for Creaking, 40 ms for Melodic and 110 ms for Striking. At the soft Creaking warning, peaks near 336 and 677 Hz remained in both signals. Some octave flags can reflect ambiguous pitch tracking. The screen does not prove that there are no audible artifacts.

For private listening with other singers, see [the blind comparison instructions](../docs/voice-lab.md#blind-listening-with-private-human-vocals). Use `--against candidate --variant physics` with the probe. Record perceived strength and effect identity separately from preference. All local EMVD lyric singers have been heard during development. Keep new acceptance voices out of tuning and preserve the original release sound until independent comparisons support a change.
