# Articulation study

The experimental model keeps the existing mono bus, parameter IDs, default settings and latency. It runs in the wide path. The probe can isolate each change on top of `pulse-body` using `follow-roll`, `ease-hold`, `paired-catch` or `valve-rattle`. The combined variant is `articulation`.

## What changed after listening

1. A faster Growl near the middle register and a shorter closure made the onset more distinct. Keeping the faster rate through a hold was a mistake. On a 241 Hz vowel the tracker preferred 80 Hz for 2.66 s even with the strongest spectral peak at 241 Hz. The acceleration now decays as the note settles. Near a three-to-one ratio full Growl also backs off. At 267 Hz on a controlled input the clock reached about 82 Hz early and returned to roughly 54 Hz on the hold.
2. On long vowels full Rasp could obscure alternate periods. Reducing the sustained contribution by up to 19% above 68% active Rasp cut a 670 ms warning on the middle-register excerpt to 90 ms. Lower depths and the initial attack retain the original grain.
3. Creaking uses the high-passed average of consecutive sung periods. It briefly attenuates selected cycles and leaves the gaps dry. A longer catch with dense spacing failed the pre-existing Ah test with 33 double-period frames out of 245. The revised spacing and register-dependent duration gave 6 frames. Abrupt cuts into silence or a quiet noise floor are tested at 44.1, 48 and 96 kHz. The change does not add a noise generator. Sustained notes can have very little Creaking away from an onset or release.
4. Rattle uses the voiced upper partials for the rebound and removes the fast random component of the excitation warp. Striking can accelerate on an accent. A full take revealed a 490 ms pitch warning at 5.42 s on the high lyrics take, outside the short excerpt. Reducing the rebound near a third of the sung pitch removed that warning. Melodic retains a more even motion.

## Native checks

Windows x64, 0.9.10, 96 samples at 48 kHz. The experimental and default builds both passed all three CTests, 47 validator checks, the native host signal suite and Pedalboard. The experimental tests include the faster onset and relaxation, cross-control isolation and zero Creaking residual after a cut. The default installation and the release configuration were left alone.

At 100% on the human Ah fixture the host reported the following. The duration column measures consecutive double-period frames. It differs from the changed-audio warning in the phrase sweep.

| Texture | Relative texture | Carrier | Longest double-period run |
| --- | ---: | ---: | ---: |
| Rasp | 0.256 | 0.949 | 90 ms |
| Growl | 0.257 | 0.928 | 150 ms |
| Creaking | 0.122 | 0.978 | 30 ms |
| Melodic | 0.197 | 0.960 | 60 ms |
| Striking | 0.252 | 0.957 | 30 ms |
| Blend | 0.172 | 0.964 | 30 ms |

The nine excerpts gave 171 native renders including dry controls. Another sweep covered 108 processed full takes at 35, 55 and 100%. Neither set flagged isolated impulses or clipped samples. The highest true peak was −1.89 dBTP. The remaining 160 ms Growl warning at 8.49 s on Freestyle overlaps a new syllable. At full depth the attack still sounds hard. The sung carrier around 248 Hz remains prominent. The warning clears at 55%.

The repeatable full-take screen included six dry anchors in addition to the 108 processed takes. The dry and full-depth host renders matched the latency-compensated probe sample for sample. The longest changed-audio warnings across the six full takes were 60 ms Rasp, 160 ms Growl, 30 ms Creaking, 40 ms Melodic, 120 ms Striking and 60 ms blend. The blend uses the indicated depth for all four knobs and Auto with Striking selected. The earlier 171-render excerpt run used the same depth for all six controls.

The paced Windows benchmark uses 64 frames at 48 kHz, a 1,333 µs budget and 450,000 blocks per run. It counts elapsed time inside processing separately from completions after the scheduled deadline. The final model under concurrent builds and rendering had zero audio-thread allocations, p99 of 217.5 µs, p99.9 of 310.7 µs, a maximum of 2,438.8 µs, three over-budget blocks and 1,476 late completions. One over-budget block had a thread-cycle count within the ordinary 99.9th percentile. The data cannot attribute every miss to the scheduler. Earlier runs had zero to three misses under varying load. The load test does not establish reliable low-buffer operation.

Repeating the same final executable without concurrent builds or renders gave zero allocations and zero processing overruns. Median processing time was 85.7 µs, p99 was 222.4 µs, p99.9 was 350.8 µs and the maximum was 947.4 µs. There were still 2,252 late completions. A late completion in this timer-driven harness does not establish a driver dropout. Check actual device callbacks separately.

## Ablations

Run `research/voice_matrix.py PROBE OUTPUT.csv INPUT.wav ...` on mono 48 kHz inputs. Each row identifies the input by hash and records the actual probe flags. The run covered nine private clips, 585 audio variants, 18 isolated folding checks and 24 tracker controls. The 4 s excerpts start at Soft 0, Low9 2.2, Mid14 5.9, High22 10.6, Singer3 high lyrics 1.7 and Freestyle 4, 13 and 16.5 s. Ah and shorter endings stop at EOF. The three Freestyle windows substitute for Scat, Rise and Glide. The originally named takes were unavailable. Several windows share a singer.

* The median upper sideband offsets on the rise substitute were 52.7, 52.7, 52.7, 70.3, 82.0, 52.7 and 52.7 Hz for original, lower floor, free 55/70/85, coupled and transient follow. The descending phrase gave 46.9 and 46.9 Hz for the first two, with the remaining values unchanged. The grid spacing is 5.86 Hz. An offset alone cannot establish naturalness.
* In 250 ms CVT Growl windows at 0.75 s and 1.75 s, peaks near 266 and 414 Hz coincided with shared envelope rates of 87 and 54 Hz. About 61% and 39% of the 81–5000 Hz power lay within 10 Hz of integer partials. In the fourth pass a cleaner 242 Hz hold retained 93% with a 58 Hz pulse. That gap is one reason to withhold an authenticity score. The vowels and singers differ.
* Mean lengths of above-threshold Rasp pulse groups had medians of 2.03 cycles without memory and 1.92 with it. Adjacent depth correlation moved from 0.01 to −0.13.
* At 12 and 24 kHz the median in-band errors of the isolated tanh function against 8× processing were −40.7 and −59.8 dB. The pressed function gave −30.7 and −48.2 dB. At 4× the pressed errors were −82.7 and −107.1 dB. These frozen shaper checks include resampling error and exclude the rest of the plug-in.
* For 3% and 6% tract shifts the median 95th-percentile applied frequencies were 615/1958 and 609/1955 Hz. The dormant zero-shift trace shows initialization values. The unshifted path does not retune those filters.
* Both pitch estimates covered the controlled high notes, vibrato and glide after the first 100 ms without a confident error above 0.75 octaves. On the eight rough CVT recordings the residual estimator covered 0–7.8% of samples above the 0.8 gate threshold versus 8.5–57.4% for the existing estimator. Those recordings have no ground-truth melody labels. Keep the existing estimator.

## Listening and limits

A single assistant listened to randomized groups before revealing the key during development. The 71 decisions included 38 ties. The identical pair tied and the repeated Ah comparison tied both times. The repeated rising phrase switched from the coupled clock to the lower floor. All within-group residual gaps were below 0.5 dB. Residual energy is only a proxy for perceived roughness.

Memory won three of nine comparisons, lost one and tied five. The 12 versus 24 kHz comparison yielded four narrow preferences, two wide and one tie. The four air conditions and the three shifts were hard to distinguish. Auto on the soft phrase left the breath clear but made texture identification difficult. There was no consistent case for a fixed free-running clock or a switch to the residual pitch tracker. This exploratory round predates the final limits on high settings.

In the final matched native comparisons, Rasp kept the words intelligible on the middle lyrics but remained grainy on the held vowel. Growl followed the female rise better at moderate depth. Creaking left the breath gaps clean and could be too faint on high legato. Striking was more distinct than Melodic and could still sound mechanical at full depth. Independent singer and engineer votes and fresh singers are outstanding. Keep this build opt-in.

## Rattle follow-up

The listener chose B on all four randomized pairs and flagged remaining distortion on Striking. B mapped to pulse-body for Rasp and Creaking and articulation for Growl and Rattle. The playback page incorrectly displayed 75% in the footer. The rendered controls were at 100%. The probe's `preferred` preset combines the four individual selections. The first three solo outputs from the `rebound` VST3 matched the selected native renders exactly over each complete test take.

The revised Rattle uses symmetric taps around the delayed voice, two smooth contact envelopes and slower pressure-driven groups. The contact signal bypasses the residual time warp, nonlinear pulse shaping and shared saturation. Full-rate peak protection remains active. The first trial lost too much of the effect on the high lyrics phrase. Adding midrange support recovered strength. Moving more motion to the slower groups gave clearer separation between strikes.

In the matched 4.2 s Striking example beginning at 3.3 s on High22 the dry-orthogonal residual fell from 0.220 to 0.211 relative to the dry RMS. After compensating gain, the 4–9.5 kHz difference fell from −27.0 to −43.7 dB relative to the dry voice. The 1–3.8 kHz difference changed from −21.5 to −22.5 dB. The high-band drop measures a change in brightness, not listener preference. Melodic on Freestyle had residual ratios of 0.131 and 0.132. Both examples use the same fixed depth and matched loudness.

Windows x64 passed the three CTests, all 47 validator checks, the native host and Pedalboard signal suites. The 114-case full-take screen at 48 kHz reported no clipped samples or impulse flags. The longest changed-audio warnings were 40 ms on Melodic and 60 ms on Striking. Repeat with the separate `WHISKY_AND_CIGARS_REBOUND=ON` build and pass `--variant rebound` to the screen below. This experiment has not been installed or selected for release.

## Rattle on sustained vowels

Trial 10 of the `rebound` experiment replaced the first follow-up described above. The release configuration is unchanged. Before comparing, save a copy of the earlier VST3 bundle. Both versions use the same host and parameter IDs.

The male and female CVT Rattle examples have passages where rapid roughness gives way to separated accents. The old Striking version retained a fast buzz through a sustained vowel. A simple reduction of its fast component sounded like tremolo. A large time shift made vowels sound hollow. After ten trials, the selected version slows the contacts as pressure falls, lets a new accent restart them, and colours the release through two resonances estimated from the singer. A small change in timing follows the slower group. Below 158 Hz its range decreases to keep the low vowel steady. Both copies use the same smoothing filter, with all reads inside the existing delay. There is no independent audio oscillator or noise layer in this branch.

The listening checks included loudness-matched dry, previous and current VST3 output. For a second check on eight passages, project each processed signal onto dry, divide out that gain, and reduce the larger residual to match the smaller RMS relative to dry. Restore the dry component and match loudness again. This second check is diagnostic only. The listening page uses the actual plug-in outputs. On long high notes the new version sounded less like continuous distortion. Short low phrases were harder to distinguish. In a randomized comparison of the penultimate version against the first follow-up, my preferences across 18 excerpts were nine new, six previous and three ties. Four of the six previous preferences were near 100 Hz. That motivated the final bass adjustment. These are development observations from one reviewer, without independent listener validation.

### Measurements

For Striking at 100%, band-pass each signal at 1.7–3.75 kHz (third-order Butterworth), take the analytic amplitude, resample to 1 kHz, divide by the mean and subtract one. Measure RMS in each modulation band with a Hann window corrected for its mean square. These dimensionless numbers describe motion within the voice. They do not measure perceived distortion.

| Recording and interval | 40–100 Hz previous | 40–100 Hz current | 17–40 Hz previous | 17–40 Hz current |
| --- | ---: | ---: | ---: | ---: |
| Ah, 0.40–1.90 s | .272 | .117 | .221 | .267 |
| High22, 3.30–7.50 s | .304 | .238 | .149 | .176 |
| Singer8 Mid, 25.85–26.71 s | .277 | .209 | .078 | .280 |
| Singer17 High, 13.20–14.40 s | .371 | .136 | .124 | .292 |
| Singer25 High, 0.58–3.58 s | .330 | .161 | .144 | .298 |

The Windows x64 VST3 passed three native tests, the 47 validator checks, the SDK host and Pedalboard suites. On the Ah, the dry-orthogonal residual divided by dry RMS was .191 for Melodic and .292 for Striking. Median power fractions around the dry harmonic ladder were .980 and .977 respectively. Neither produced double-period frames. The native source test now checks the slower contacts and the return to silence at 44.1, 48 and 96 kHz.

On six full recordings, all 18 solo renders of Rasp, Growl and Creaking at 100% were sample-identical to the first follow-up. The 114-render depth and blend screen had a maximum peak of −1.88 dBTP. The longest changed-audio pitch flags were 40 ms Melodic, 120 ms Striking and 40 ms blend. The separate [audio inspection](../docs/audio-quality.md) uses more recordings and a different pitch test. Run it with `--effect melodic --effect striking` on capture and supply the personal CVT folder at analysis time.

The final inspection used 24 human recordings and 120 renders (15.38 minutes). The 48 full takes covered both characters at maximum depth. All 72 automation cases matched across block sizes. There were no click, dropout, flat-top, zipper or pause alerts. The calibration met its required thresholds. The report still exits nonzero with five alerts at two positions.

* Singer8 Mid at 26.882 s reaches full scale in the input. The output samples surrounding this point match dry for both characters. The interpolated peak is +0.039 dBTP dry and +0.020 dBTP processed. This accounts for four alerts. Across the take the 4–9.5 kHz difference for Striking fell from −28.68 to −34.69 dB relative to dry.
* Singer17 High at 13.162 s has a 1.48 s pitch warning in Striking. The tracker selects 133 Hz dry and 266 Hz wet, while the strongest partials in both stay near 265 and 530 Hz. Listening did not reveal an octave jump. The detector flag remains visible.

One separate brightness review appeared on Singer15 Low in Melodic. The upper-band residual rose from −61.7 to −58.6 dB relative to dry. No distinct click was audible there. The peak and limiter review markers are not independently labeled. A clean click screen cannot certify the absence of distortion.

## Pressure and recovery

Trials 11–25 explored how to separate individual contacts without adding a continuous buzz. In trial 25 two pressure followers respond to the preceding closure. Their difference shapes the release. A small push from each sung cycle changes contact timing. Striking keeps a short attack. At moderate depth Melodic follows the smoother pressure envelope and reduces the high-frequency edge. The opening weakens on bright syllables. On sparse vowels a half-period sum brings out even harmonics, with less reinforcement during bends. A tracking notch acts only on the added signal to protect the sung fundamental.

### Listening

I compared the renders with dry singing and listened to the male and female CVT examples for the transition from roughness to distinct pulses. Striking now separates successive accents more clearly. Melodic sounds smoother on connected vowels. The high /u/ can still wobble regularly, and the effect can disappear perceptually on short lyrics. Trial 24 lost the Melodic comparison against 0.9.10 by 7 wins to 9 losses with 8 ties. This prompted the softer closure in trial 25.

The table gives provisional solo ratings on twelve EMVD development excerpts, up to 3.1 seconds each. Times are offsets in the original clear takes. Zero records a failed identification. The last row counts preferences for the candidate, the default 0.9.10 build and ties, in that order. The comparison matched the relative RMS of the component orthogonal to dry and then loudness. This approximates equal effect strength. Perceived roughness can differ.

| Singer | Register | Material | Start (s) | Melodic 50% | Melodic 75% | Striking 50% | Striking 75% |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3 | Low | a | 0.979 | 9 | 8 | 9 | 9 |
| 4 | Low | u | 0.876 | 9 | 9 | 9 | 9 |
| 15 | Low | lyrics | 10.550 | 8 | 9 | 9 | 9 |
| 11 | Low | lyrics | 6.430 | 9 | 8 | 9 | 9 |
| 22 | Mid | i | 1.104 | 9 | 9 | 9 | 9 |
| 14 | Mid | a | 0.831 | 9 | 9 | 9 | 0 |
| 23 | Mid | lyrics | 3.460 | 9 | 9 | 9 | 8 |
| 24 | Mid | lyrics | 6.730 | 8 | 8 | 8 | 9 |
| 9 | High | u | 1.149 | 8 | 8 | 8 | 8 |
| 8 | High | a | 0.000 | 9 | 9 | 9 | 9 |
| 19 | High | lyrics | 11.370 | 8 | 9 | 9 | 9 |
| 17 | High | lyrics | 11.660 | 8 | 9 | 9 | 9 |
| Median | | | | 9 | 9 | 9 | 9 |
| Wins / losses / ties | | | | 5 / 4 / 3 | 8 / 3 / 1 | 8 / 2 / 2 | 9 / 1 / 2 |

Melodic ratings came from the randomized matched-strength comparison in trial 25. Striking ratings came from trial 24 at the indicated knob settings, with a separate matched-strength comparison. Striking changed by less than 0.000001 in absolute sample value on these excerpts at 50%, 75% and 100% in trial 25.

**Confidence is limited.** I reported a difference on four of eight identical controls in trial 24. In a separate randomized dry versus processed check of trial 25 at matched loudness, I identified the processed take in 8 of 12 pairs for each character. This used singers 4, 22, 8, 15, 23 and 17 at both depths without changing the amount of effect. Neither the listener nor the material was independent of tuning. The medians describe development listening only. The [held-out acceptance test](AUTHENTICITY_PLAN.md) remains open.

### Trial 25 verification

Windows x64, experimental VST3 SHA-256 `ac937247c9c89e10871fcae096f950d3b17afe1b7f8ae6ca284ef52c08529c4a`. Three CTests and 47 validator checks passed, as did the SDK host and Pedalboard suites at 44.1, 48 and 96 kHz. At full depth on Ah, the relative residual and harmonic carrier fraction were .231 and .976 for Melodic, .260 and .970 for Striking. All 18 solo renders of the other three controls matched trial 10.

The 114-render screen peaked at −1.66 dBTP with no clipped samples or impulse flags. The longest changed-audio pitch warning for each Rattle character and the blend was 40 ms. A separate in-memory inspection of 24 recordings covered 48 full-depth renders and 72 automation cases. Block-size differences stayed below 0.000001. There were no click, dropout, flat-top, zipper or pause alerts. Two recordings need qualification.

* Singer17 High triggered octave warnings near 10.37 and 13.14 seconds, lasting up to 1.48 seconds. The dominant partials remained near 267/534 Hz and 265/531 Hz respectively in dry and processed audio. I heard no octave jump.
* Singer8 Mid already reached full scale. Near 16.19 seconds Striking peaked at +0.046 dBTP versus +0.022 dry. Near 26.86 seconds Melodic reached +0.042 dBTP versus +0.039 dry. I heard no clear clipping. Leave headroom for these intersample peaks.

## Repeat the checks

Use the native toolchain in the README and configure a separate build with `-DWHISKY_AND_CIGARS_ARTICULATION=ON -DBUILD_TESTING=ON`. Build the usual targets plus `whisky-and-cigars-probe`. Run CTest and the host signal suite with `--vocal-model`. To repeat the full-phrase screen on Windows x64, supply the existing local singing takes as separate arguments.

```text
python tests/check_articulation.py --bundle build/contact/bin/whisky-and-cigars.vst3 --probe build/contact/whisky-and-cigars-probe.exe --host build/ci-test-host/Release/whisky-and-cigars-host.exe --arch x86_64-win --out build/private-screen INPUT.wav ...
```

The screen checks latency and dry identity, compares the full-depth output against the probe and reports pitch, true peaks and impulses. Add `--audio` to retain local renders. Use `tests/voice_trials.py --probe PROBE --against pulse-body --variant articulation --match-residual --out PRIVATE_DIR INPUT.wav ...` for randomized listening with repeat and identity controls. Keep the inputs, listening keys and renders private.
