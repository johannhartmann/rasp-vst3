# Experimental vocal model

**Decision — retain 0.9.10 as the default.** The new Growl merits more listening. Revise Rasp on high voices. The evidence does not establish a general improvement in authenticity. This build is separate from the archived [0.9.11 experiment](LISTENING_011.md). Use a separate build directory and avoid installing both builds in a host scan path. They share the same plug-in ID, state, parameter mapping, latency and version.

## Reproduce locally

Run from the repository root with the usual [build prerequisites](../README.md) and NumPy and SciPy. These commands use a single-configuration Ninja build. With a multi-configuration generator add `--config Release` and use the executable under `Release`. Omit the .exe suffix on macOS.

```powershell
cmake -S . -B build/vocal12 -G Ninja -DCMAKE_BUILD_TYPE=Release -DTHROAT_RIOT_VOCAL_MODEL=ON -DBUILD_TESTING=ON
cmake --build build/vocal12
cmake --build build/vocal12 --target throat-riot-probe
ctest --test-dir build/vocal12 -C Release --output-on-failure
python research/vocal_probe.py build/vocal12/throat-riot-probe.exe --controls --frames --out build/vowel-study
python tests/check_vst.py build/vocal12/bin/throat-riot.vst3 --vocal-model
```

The last command needs the signal-test environment. Append `--host PATH --arch x86_64-win` for the native Windows x64 test host. The baseline uses the normal CMake options without the experimental flag. The offline probe contains both engines independently of the flag. The wide core at 48 kHz takes 66 samples. The plug-in pads that path to the historical 96 samples. The old single-knob engine stays on the original path.

Pass additional mono 48 kHz WAV files after the probe path to replace the bundled Ah. Use distinct stems and a new output directory. Set `--rasp 35 --growl 100 --auto 100` for other settings. Defaults are 55%, 50% and 0% respectively, tested separately. The output folder contains private audio. Keep inputs, traces, answers and generated files under ignored paths.

- `results.csv` records the SHA-256 of decoded input samples, duration with gate above 0.8, time below 140 Hz, time at the old 3.08 floor, adjacent closure statistics, pressure transitions and differences relative to dry. Closure correlation uses wet minus dry versus dry with aperture below 0.55 and strong voicing. Band modulation uses the envelope of the actual audio. Internal roll is a separate measurement.
- `--frames` adds 80 ms windows every 10 ms. Use the dry autocorrelation estimate, half and third grids, harmonic power fraction, periodicity, upper sideband offset and phase agreement alongside gate, pressure and estimated resonance trajectories. The periodicity ratio is a dry-period autocorrelation proxy. Missing pitch estimates stay blank. The 25 Hz harmonic tolerance here differs from the held-Ah guard. Avoid comparing these numbers directly to the CVT study.
- `--trace` includes the internal arrays in compressed NumPy files. `run.json` records the base revision, flags and executable hash. The hash identifies local builds with uncommitted changes. The trace and extra clean synthesis filter are absent from production code.

## Isolate changes before combining them

Repeat `--variant` in the probe command to compare any subset. Use `--probe build/vocal12/throat-riot-probe.exe --variant memory` with [voice_trials.py](../docs/voice-lab.md#blind-listening-with-private-human-vocals) for one blind comparison against the baseline. Use the VST3 bundle instead of the probe for host acceptance.

| Issues | Conditions and decisions |
| --- | --- |
| #3, #14 | Keep the technical guards. On the 167 Hz Ah, reject more than 350 ms uninterrupted two- or three-period dominance or less than 50% median harmonic power at full Rasp or Growl. Check permanent and transient AM, a lower pitched replacement and dry audio. Retain the previous two-period limit for the other textures. |
| #11, #6 | Compare `aligned`, `closure`, `half`, `linear` and `source`. Delay the reflection coefficients with the excitation. Apply partial obstruction, a flow derivative and slow level compensation before synthesis. Keep a quarter of direct nonlinear colour and protect the low fundamental with a single 170 Hz stage. |
| #4 | Compare `floor`, `free55`, `free70`, `free85`, `sustained` and `coupled`. The sustained 77 Hz condition tests 2:1 and 3:1 capture. The candidate uses a lower free rate, phase pull with hysteresis and progressively weaker coupling on stable vowels. |
| #5 | `memory` adds recovery and a group-dependent timing shift. The existing pulse draws for Creaking are preserved. The combined build also relaxes sustained Rasp contrast. |
| #10, #12 | Compare `wide`, `cubic`, `wide-cubic`, `narrow`, `no-air`, `hiss` and `candidate`. The candidate uses a nominal 24 kHz core, 22 LPC coefficients, cubic residual reads and filtered turbulence following gate, excitation and aperture. The pitch analysis stays near 12 kHz. |
| #8 | `effort`, `half-random` and `no-random` vary random engagement. Candidate pressure follows energy relative to the phrase, releases and pitch stability with a quarter of the original random contribution. A new accent can occur during legato. |
| #13 | Keep polarity steering. Leave `yin` and `tilt` as offline alternatives. The residual CMNDF prototype lost too much voiced coverage on already rough examples. |
| #7 | Compare `null`, `filter-only`, `filter`, `damping`, `shift3` and `shift6`. Matched damped resonators approximate a small vowel displacement in parallel. The experiment is separate from the LPC synthesis filter. No adaptive shift is enabled in the candidate. |

## Windows x64 evidence

The six development inputs were Ah, Soft, Freestyle and three local EMVD lyrics takes spanning low, medium and high registers. The other original inputs Rise, Scat and Glide were unavailable locally. A generated 156–233 Hz glide checks tracking only. Human recordings and synthetic controls are reported separately.

The 24 renders covering two builds, two textures and six inputs matched their corresponding native VST3 outputs sample for sample at 48 kHz. Median clean reconstruction error fell from −35.75 to −132.54 dB. Median closure correlation was −0.42 for Rasp and −0.71 for Growl. Adjacent pulse correlation changed from +0.01 to −0.13. Inverting the six takes changed neither the steered cycle nor the location of the closure. Scaling input amplitude to one quarter preserved the transition counts with both textures and Auto enabled.

| Median difference relative to dry | Rasp 55% | Growl 50% |
| --- | ---: | ---: |
| 0.9.10 whole band | −15.89 dB | −18.28 dB |
| Candidate whole band | −18.60 dB | −17.23 dB |
| 0.9.10 at 5.2–10 kHz | −26.24 dB | −26.85 dB |
| Candidate at 5.2–10 kHz | −11.35 dB | −15.04 dB |

On steady controls the candidate's median internal roll was 54.8, 55.8, 55.1, 55.8, 55.5 and 55.9 Hz at 156, 233, 267, 294, 370 and 414 Hz. The sustained condition reached 78.1 and 77.8 Hz at 156 and 233 Hz. On richer synthetic vowels at full Growl the measured 300–1200 Hz envelope peaked at 55.3–56.7 Hz across 44.1, 48 and 96 kHz. On CVT M 255, gate coverage above 0.8 fell from 19% to 1% with residual CMNDF. Neither estimator is ground truth on these recordings. The synthetic 550 and 700 Hz controls were tracked within 50 cents after startup.

On Ah at full depth, Rasp and Growl produced maximum lock runs of 90 and 260 ms with median carrier fractions of 0.955 and 0.901. On a high development phrase the earlier Growl prototype produced a 1.86 s pitch disagreement at 50%. The final candidate reduced this to 20 ms. The full-depth Ah image-band test measured below −103 dB relative to the effect. This checks upsampling images only. In-band folding and the separate high-oversampling shaper comparison remain open.

## Listening decision for #9

The generated files contain complete phrases. I audited two excerpts per trial at 0–4.4 and 7–11.4 seconds from three additional EMVD singers reserved for this round, with random A/B order at 50 and 75%. This was one assistant assessment. No independent listener votes or matched clean and naturally rough performances of the same words were available.

| Register | Rasp wins / losses / ties | Growl wins / losses / ties |
| --- | --- | --- |
| Low | 0 / 0 / 2 | 2 / 0 / 0 |
| Middle | 0 / 0 / 2 | 1 / 1 / 0 |
| High | 0 / 2 / 0 | 1 / 0 / 1 |

I identified the texture in 8 of 12 pairs. The identical pair tied. The repeated comparison changed to a tie. Exclude both controls. The high Rasp vowel around 3.9 s had audible flutter or buzz in both candidate comparisons. In the middle register the first vowel at 0.4 s and the sustained end at 1.6 s led to opposite Growl preferences. None of these twelve candidate renders showed a pitch disagreement longer than 20 ms or a flagged isolated spike. Those checks missed the audible problem on high Rasp.

As a strength check, 75% candidate Rasp versus 55% reference brought the effect RMS within 0.6 dB on Ah and Freestyle. Soft still differed by 1.7 dB. Equal effect energy does not ensure equal perceived roughness. Require multiple independent full-phrase votes and repeat the intensity-matched comparison before changing the default. The alternative resonance and tilt conditions remain inconclusive.

Windows x64 passed the native host, Pedalboard, Steinberg validator and CTest checks. The two synthetic lab voices produced zero impulse flags and no overloads across 100 settings and 20 stress cases. The highest stress estimate was −1.15 dBTP. This study does not cover Cubase playback, Windows ARM64 or macOS hardware.

### Timing at 48 kHz on this Windows machine

The ten-minute paced 64-frame run overlapped compilation and rendering. It reported no allocations, 130.8 µs at p99, 2,705.9 µs maximum, 2 DSP overruns and 653 late schedules in 450,000 blocks. The sustained zero-overrun goal is still open.

Two separate 30-second ASIO4ALL runs through the candidate VST3 reported zero processing overruns, callback overruns and driver xruns. At 128 frames p99 was 123.4 µs, with one callback gap above two blocks. At 64 frames p99 was 71.5 µs, with eight such gaps and a maximum interval of 12.86 ms. Investigate scheduling and driver behavior before recommending low-buffer live use.

## Second pass on high Rasp

The original measurements above describe the first 24 kHz candidate. Use `--variant previous-rasp` to reproduce its Rasp path. The current experimental build gradually shifts from the engagement latch to a continuous effort envelope between 175 and 295 Hz. It shares some closure depth between neighbouring cycles, limits timing displacement, reduces turbulence on high notes and recovers some vowel presence. The fast voicing gate still closes on consonants. The change is confined to Rasp. The native source test compares high-register Growl, Creaking and Rattle against the previous model sample for sample.

Use the same mono WAV at 48 kHz on both sides. Replace the example input with a local high vocal to exercise the transition. The Ah fixture mostly stays below the transition.

```powershell
python tests/voice_trials.py examples/input/ahh.wav --probe build/vocal12/throat-riot-probe.exe --against previous-rasp --variant candidate --effect rasp --depth 55 --depth 75 --out build/legato-comparison
```

On the 2.4–5.1 s excerpt that prompted the revision, the 10th percentile of effect energy relative to dry in active 10 ms frames rose from −40.9 to −32.1 dB at 75% Rasp. The 90th percentile changed from −12.4 to −11.2 dB. The effect now recedes less on connected notes. Across four high takes the difference signal grew 1.1–1.9 dB at equal settings. This is a potential preference bias even with equal playback loudness.

| Blind comparison | Candidate wins / losses / ties | Control observations |
| --- | --- | --- |
| 75% Rasp vs 0.9.10, four additional singers | 1 / 1 / 2 | The repeat reversed preference |
| 75% Growl vs 0.9.10, same singers | 1 / 1 / 2 | The identical pair tied |
| 55% and 75% Rasp vs first candidate, four high takes | 2 / 2 / 4 | One false preference on an identical pair |

The first session covered the phrases in successive 4.4 s windows through 13.2 s, plus the ending when available. I identified six of eight textures. The second session used 1.4–5.8 s and 8–12.4 s. It included the original problem voice and does not constitute a fresh holdout. A softer reopening with extra pulsed air had no consistent advantage in a separate four-voice comparison. Keep the connected version available for audition. Neither comparison supports a release change.

One additional high take raised a 1.48 s pitch warning from 13.14 s under both baseline and candidate Growl. The dry estimate was 133 Hz and the processed estimate 266 Hz. The two strongest spectral peaks stayed near 266 and 534 Hz in both signals. I heard no octave jump. Keep the warning visible as an ambiguous case.

Both CTest configurations, the native Windows x64 signal tests, Pedalboard and all 47 validator checks passed. The probe and host matched on twelve renders of six inputs at 75% Rasp or Growl. On two synthetic voices the hot Rasp sweep and stress tests covered 44 cases, peaking at −1.32 dBTP with no impulse flags or measured block-size differences. Two 30-second ASIO runs reported zero processing overruns, callback overruns and xruns. The 128- and 64-frame tests still had 14 and 13 callback gaps above two blocks, respectively.

The ten-minute paced test ran without parallel builds or renders at 48 kHz with 64-frame blocks. It reported no allocations, 51.9 µs median, 109.3 µs p99, 215.7 µs p99.9, 2,808.7 µs maximum, 17 processing budget misses and 579 late schedules in 450,000 blocks. The clock measures elapsed time and cannot distinguish a descheduled thread from extra DSP work. The previous run used different machine load. The live performance target remains open.
