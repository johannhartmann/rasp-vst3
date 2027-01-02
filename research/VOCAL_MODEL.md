# Experimental vocal model

**Decision — retain 0.9.10 as the default.** The new Growl merits more listening. The [fourth pass](#fourth-pass-on-texture-identity) tests all five textures. The [fifth pass](#fifth-pass-on-vowel-texture-and-short-accents) keeps two additional variants in the offline probe. The [sixth pass](#sixth-pass-on-the-growl-pulse) compares a new Growl balance with the baseline. The evidence does not establish a general improvement in authenticity. This build is separate from the archived [0.9.11 experiment](LISTENING_011.md). Use a separate build directory and avoid installing both builds in a host scan path. They share the same plug-in ID, state, parameter mapping, latency and version.

## Reproduce locally

Run from the repository root with the usual [build prerequisites](../README.md) and NumPy and SciPy. These commands use a single-configuration Ninja build. With a multi-configuration generator add `--config Release` and use the executable under `Release`. Omit the .exe suffix on macOS.

```powershell
cmake -S . -B build/vocal12 -G Ninja -DCMAKE_BUILD_TYPE=Release -DWHISKY_AND_CIGARS_VOCAL_MODEL=ON -DBUILD_TESTING=ON
cmake --build build/vocal12
cmake --build build/vocal12 --target whisky-and-cigars-probe
ctest --test-dir build/vocal12 -C Release --output-on-failure
python research/vocal_probe.py build/vocal12/whisky-and-cigars-probe.exe --controls --frames --out build/vowel-study
python tests/check_vst.py build/vocal12/bin/whisky-and-cigars.vst3 --vocal-model
```

The last command needs the signal-test environment. Append `--host PATH --arch x86_64-win` for the native Windows x64 test host. The baseline uses the normal CMake options without the experimental flag. The offline probe contains both engines independently of the flag. The wide core at 48 kHz takes 66 samples. The plug-in pads that path to the historical 96 samples. The old single-knob engine stays on the original path.

Pass additional mono 48 kHz WAV files after the probe path to replace the bundled Ah. Use distinct stems and a new output directory. Set `--rasp 35 --growl 100 --auto 100` for other settings. Defaults are 55%, 50% and 0% respectively, tested separately. The output folder contains private audio. Keep inputs, traces, answers and generated files under ignored paths.

- `results.csv` records the SHA-256 of decoded input samples, duration with gate above 0.8, time below 140 Hz, time at the old 3.08 floor, adjacent closure statistics, pressure transitions and differences relative to dry. Closure correlation uses wet minus dry versus dry with aperture below 0.55 and strong voicing. Band modulation uses the envelope of the actual audio. Internal roll is a separate measurement.
- `--frames` adds 80 ms windows every 10 ms. Use the dry autocorrelation estimate, half and third grids, harmonic power fraction, periodicity, upper sideband offset and phase agreement alongside gate, pressure and estimated resonance trajectories. The periodicity ratio is a dry-period autocorrelation proxy. Missing pitch estimates stay blank. The 25 Hz harmonic tolerance here differs from the held-Ah guard. Avoid comparing these numbers directly to the CVT study.
- `--trace` includes the internal arrays in compressed NumPy files. `run.json` records the base revision, flags and executable hash. The hash identifies local builds with uncommitted changes. The trace and extra clean synthesis filter are absent from production code.

## Isolate changes before combining them

The table below records the first experiment. Use `previous-rasp` for that combined build, `v2` for the connected Rasp revision, `v3` for the third pass and `candidate` for the latest experiment.

Repeat `--variant` in the probe command to compare any subset. Use `--probe build/vocal12/whisky-and-cigars-probe.exe --variant memory` with [voice_trials.py](../docs/voice-lab.md#blind-listening-with-private-human-vocals) for one blind comparison against the baseline. Use the VST3 bundle instead of the probe for host acceptance.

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

The original measurements above describe the first 24 kHz candidate. Use `--variant previous-rasp` to reproduce its Rasp path. The second experimental build gradually shifts from the engagement latch to a continuous effort envelope between 175 and 295 Hz. It shares some closure depth between neighbouring cycles, limits timing displacement, reduces turbulence on high notes and recovers some vowel presence. The fast voicing gate still closes on consonants. The change is confined to Rasp. The native source test compares high-register Growl, Creaking and Rattle against the previous model sample for sample.

Use the same mono WAV at 48 kHz on both sides. Replace the example input with a local high vocal to exercise the transition. The Ah fixture mostly stays below the transition.

```powershell
python tests/voice_trials.py examples/input/ahh.wav --probe build/vocal12/whisky-and-cigars-probe.exe --against previous-rasp --variant v2 --effect rasp --depth 55 --depth 75 --out build/legato-comparison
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

## Third pass on excitation, resonance and phrasing

**Decision.** Leave 0.9.10 selected by default. The new Growl is worth testing with independent listeners. Rasp has yet to demonstrate a consistent advantage. All of these changes are confined to the experimental voice path. The stable plug-in and candidate share a class ID. Keep the candidate outside host scan directories.

| Probe variant | Change relative to `v2` |
| --- | --- |
| `flat-source` | Remove direct post-synthesis colour from Rasp. Keep the pulse, displacement, friction and existing level safeguards. |
| `excitation` | Add a bounded symmetric contrast term to the residual before LPC synthesis. Its depth follows closure, attack, strain and clarity. The extra contrast helps quieter material. |
| `resonant` | Drive two pairs of damped resonators from the input and Growl obstruction. Subtract the unshifted responses. Smooth the movement toward lower vowel resonances and back off with unstable estimates, pitch bends and high notes. |
| `phrasing` | Measure residual peak power relative to mean power per vocal cycle. Combine smoothed pulse concentration with the existing accent, carry and release envelopes. Reduce Rasp and Growl on weaker syllables without raising the requested maximum. |
| `v3` | Enable excitation, resonance and phrasing together. The original Creaking and Rattle paths from `v2` remain intact. |

The probe now exposes pulse concentration, the expression envelope before limiting, active Rasp and Growl, and the shifted resonance frequencies. Rebuild the probe together with the Python reader. These signals describe a model of singing. The resonance estimates summarize broad LPC regions and are unreliable when only a few harmonics are present.

```powershell
python research/vocal_probe.py build/vocal12/whisky-and-cigars-probe.exe --variant v2 --variant flat-source --variant excitation --variant resonant --variant phrasing --variant v3 --frames --trace --out build/source-ablation
python tests/voice_trials.py examples/input/ahh.wav --bundle build/vocal12/bin/whisky-and-cigars.vst3 --depth 65 --match-residual --effect rasp --effect growl --out build/source-blind
```

### Blind listening and limitations

I auditioned three human lyrics takes spanning low, middle and high registers. Each trial played dry, A and B in that order. I heard excerpts starting at 0, 5.5 and 10 seconds for up to 4.35 seconds each. I committed my choices to local notes before opening the key. These are exploratory listening impressions from one assistant. The CVT examples informed the target texture by ear. They do not provide matching clean phrases for this test.

Each whole phrase was level matched with true-peak headroom. The second match minimized energy left after removing a scaled copy of dry. Against a fixed 65% on 0.9.10, the candidate needed 77–81% Rasp and 60–65% Growl to get within 0.19 dB. A match in residual energy cannot guarantee the same perceived intensity. In particular, the usual knob positions could sound weaker on Rasp. Keep the fixed-setting and residual-matched results separate.

| Texture | Candidate wins / losses / ties | Listening notes |
| --- | --- | --- |
| Rasp | 0 / 0 / 3 | Words stayed clear. The grain was still regular on held vowels. On the high take I confused it with Growl. |
| Growl | 2 / 0 / 1 | Less buzz on a sustained middle note and slightly less flutter on a low ending. No clear preference on the high take. |

I identified five of six primary textures, picked a side on the identical pair and changed a tie to a preference on the repeat. Both controls undermine confidence. The votes do not establish a 9/10 or justify a release. A separate [blind listening package](../docs/voice-lab.md#blind-listening-with-private-human-vocals) covers three other voices at the same reference depth with all five texture choices, one repeat and one identical pair. This is a pilot. Some singers have been used in prior tests. Independent results are pending.

A separate fixed-depth session contains 36 Rasp and Growl pairs at 50%, 75% and 100% plus three repeats and three identical pairs. It uses six singers, two per register. One high singer overlaps the pilot. At these three settings, the median candidate residual relative to the reference changed by −1.39, −1.22 and −1.02 dB on Rasp and +0.76, +0.84 and +0.26 dB on Growl. No impulse flags appeared. A middle-register phrase at 7.82 s produced a pitch warning up to 270 ms on Growl. Both versions tracked around 202 Hz while the dry estimate was near 101 Hz. Spectral peaks near 203, 405 and 609 Hz remained in all three signals. I heard no abrupt octave change. The full fixed-depth session awaits listeners.

### Signal checks

- Six experimental plug-in renders matched the offline probe sample for sample. The final rebuild reproduced the six audition files to within one 24-bit PCM step after applying the listening gain. The sustained Ah at full depth showed 50 ms and 260 ms maximum continuous two-period dominance for Rasp and Growl, respectively. Their carrier fractions were 0.951 and 0.902.
- The nine-input screen at 75% and 100% Rasp or Growl had a longest pitch warning of 120 ms against the dry estimate using a 650 Hz ceiling. The blind pilot had a separate impulse flag at 10.902 s on high Growl. I heard the start of a word without a distinct click.
- On the low-register panel take, Striking Rattle near 17.66 s gave a half-frequency estimate for 410 ms on the candidate and 370 ms on the reference. I heard added roughness without a clear octave jump. Keep the warning. The unadjusted candidate reached +0.08 dBTP on this input and the reference reached +0.07 dBTP. Matched panel playback stayed below −6.2 dBTP.
- Both CTest builds, the native Windows x64 host, Pedalboard and all 47 validator checks passed. The two synthetic stress voices produced 48 sweep and automation cases with no impulse flags and a maximum of −1.14 dBTP. Synthetic material did not contribute to listening preferences.

### Windows timing

The wide LPC calculation accumulates adjacent lags together while preserving sample order within each lag. This allows vectorization. The new resonators retune once per twelve internal samples. The 30-second ASIO4ALL checks at 48 kHz reported no processing or callback overruns and no xruns. At 128 and 64 frames the respective processing p99 values were 160.3 and 88.6 µs. There were 3 and 39 callback gaps over two blocks, including one gap of 12.9 ms at 64 frames. The ASIO driver reported an output latency of 8.75 ms at 64 frames.

At 48 kHz, `whisky-and-cigars-modern --paced` processed 450,000 blocks of 64 samples over ten minutes. It recorded zero allocations, 53.4 µs median, 113.6 µs p99, 202.8 µs p99.9, 1,976.4 µs maximum and 357 late completions relative to the schedule. Two processing times exceeded 1,333.3 µs. Both took more thread cycles than the 99.9th percentile of 487,442 cycles. Windows thread cycle counts are diagnostic and cannot establish the cause. The command intentionally fails on any budget miss. The last run had 17 misses, but these were separate runs under uncontrolled system load. The low-buffer target remains open.

## Fourth pass on texture identity

**Experimental only.** This round tested whether a listener could distinguish five textures across different registers. The identity and preference tests below use human singing. These are exploratory assistant judgments on development material. No independent panel has scored this revision.

The probe keeps `v3` for the preceding experiment. Compare it to `grain`, `roll`, `catch` and `chatter` to enable one revision at a time. Use `candidate` for the combined model. The probe and the CMake opt-in build share the same implementation. The standard build retains the 0.9.10 settings.

- **Rasp** uses a bounded estimate of the last contact and its rebound. It changes the upper partials of the excitation more than the timing of the lead. Earlier versions varied pulse gain and timing together. One made the pitch tracker report the lower octave throughout the 75% Ah. A later wide treble boost was too static on the sustained note and too buzzy on a soft release. The remaining emphasis follows lower, darker vowels and recedes on release.
- **Growl** delays the obstruction and advances the reopening. A short filtered pulse follows that opening. The existing resonances still follow the vowel. On Ah at 75% the longest multiple-period warning reached 350 ms. This leaves no safety margin against the current guard.
- **Creaking** varies accent length with release, intensity and bending. A new attack or deeper release offers stronger evidence for a new catch than small level oscillations. An extra timing sweep produced an audible burble and was discarded. On five 75% excerpts the revised catch received two preferences, two ties and one loss against `v3`.
- **Rattle** accumulates energy and releases it in groups of contacts. Striking varies the contact rate and depth as the group builds and recovers. Melodic keeps more continuous upper partials.

### What the listening tests showed

An intermediate version was compared against the standard model on 4.3 s excerpts of low9, mid14 and high22. The offline probe rendered all five choices at 75%, Auto off. The order and side were hidden. I identified only **2 of 15** primary textures, favored the candidate six times, preferred the reference twice and tied seven times. My provisional scores ranged from 5 to 8. I also chose a side on the identical pair and changed a tie to a preference on the repeat. These controls undermine the preference counts. No rating from this test qualifies a texture for release.

Before the group change the two Rattle characters differed mostly in level. Across eight takes the correlation of the RMS envelopes of wet minus dry was 0.97–0.99. After the change it was 0.50–0.76 at the same knob position. This check uses non-overlapping 20 ms frames above 6% of the maximum Melodic difference level. It describes the timing of the change and cannot indicate whether a human could make the sound.

For a separate two-way identification test I compared Melodic at 66% with Striking at 44–54%. Full-phrase residual energy relative to dry differed by at most 0.28 dB. The dry clip came first, followed by both versions in random order. I identified the character correctly on seven of eight excerpts, missing Freestyle. The set also included Ah, low9, mid14, high22, Soft, a high sustained ending and a mid-register phrase. This easier two-way task cannot be compared directly to the five-way test. The next acceptance decision still needs independent identification and matched-strength preference at 50% and 75% on held-out voices.

### Stress checks on Rattle

I compared two reductions of the low-frequency contribution on high sustained vowels. The stronger reduction lost four of eight full-depth comparisons with one win and three ties. A smaller reduction lost three with one win and four ties. Both decreased the longest Melodic pitch warning on a high ending from 350 to 70 ms. On a low-register take, the maximum Melodic warning dropped from 410 to 10 ms while Striking still reached 250 ms. I kept the smaller reduction for further testing because of these changes in pitch estimates. Neither version won on listening.

A separate 410 ms Striking warning at 75% on the earlier grouped model occurred around 17.66 s. Peaks around 254, 509 and 763 Hz remained present and the tracker chose half that frequency. An impulse flag around 1.458 s at 50% coincided with a consonant. I heard no distinct click. The dry recording already reached +0.055 dBTP. Leave headroom for comparisons.

### Level-matched native Rattle comparisons

Each session included 20 randomized pairs plus two repeats and two identical trials. The Windows x64 VST3 ran at 48 kHz on low9, mid14, high22, Soft and Freestyle. I listened to up to 4.2 seconds starting at the strongest 3.9-second region of each dry clip, selected by summed 100 ms RMS. This was an excerpt test using development material. The listener page retains the full phrases.

For the first session, I used `--match-residual` against 0.9.10 at 50% and 75%. Candidate controls ranged from 26 to 51% for Melodic and 34 to 58% for Striking. The largest residual energy discrepancy was 0.30 dB. I labeled 14 of 20 correctly, chose the candidate four times, chose 0.9.10 three times and tied 13. Both identical trials tied. Preference was consistent on one of two repeats. Candidate medians were 6 and 6 for Melodic and 6 and 7 for Striking in order of increasing reference depth. These raw impressions include misidentified trials and were not screened by perceived strength. A score of 5 on a faint low ending indicates inadequate audibility.

At the same knob positions I identified 17 of 20, but the new model won only three pairs, lost ten and tied seven. All four candidate medians were 6. One of two identical pairs tied and one repeat reversed preference. Relative to the reference, whole-phrase residual energy was higher by 3.28–5.51 dB on Melodic and 2.26–3.31 dB on Striking. This motivated reducing the rebound emphasis while retaining the two timing patterns. These trials preceded that correction.

In the corrected build the differences at the same knob positions ranged from −0.16 to +1.22 dB for Melodic and −0.63 to +0.06 dB for Striking. I identified 13 of 20, with two wins, six losses and twelve ties. All four medians were 6. One identical pair elicited a preference and one repeat reversed it. I also rejected a separate moving-resonance version after four wins, five losses and a tie on ten development excerpts. It added a whistle on one high vowel.

### Protecting the lead

In a three-way test at 75%, I compared Rasp, Growl and Creaking on three held vowels and five sung excerpts. I got the entire order right on only two of the eight sets. The high U exposed a motor-like tone. Around a 234 Hz lead note, Growl added lines at 179 and 288 Hz, both about 22 dB below the strongest peak.

I tested a broad notch tracking the dry fundamental on the difference signal. On six comparisons per effect it had one win, one loss and four ties on Rasp, and four wins and two losses on Growl. It could attenuate the effect by 3.56 dB on a quiet phrase. I removed the Rasp notch, reduced the correction on low notes and partially compensated the level on darker vowels for Growl. The revised Growl won three, lost two and tied three on eight excerpts against the version without the filter. Gains in this section are still provisional.

I rejected two clock variations. The first varied roll speed according to the energy of the previous obstruction. A high development phrase acquired a 2.50 s discrepancy at 75% Growl, with a tracked frequency of 80 Hz instead of 240 Hz. Restricting the change to the onset reduced that warning to 30 ms, but this version lost five of nine comparisons, won two and tied two. The candidate retains the earlier clock.

I also rendered the existing accents from `motion_accents.py` via native VST3 automation at 10 ms intervals, scaling each solo control to a maximum of 75%. Ten randomized development comparisons covered the Ah and two excerpts each from two mid-register singers, one comparison per effect and excerpt. I preferred a constant setting five times, the manual pass three times and full Auto twice. The effects differed in strength. These preferences give little evidence for prioritizing Auto over improving the sound of one sustained vowel.

### Current experimental checks

Windows x64 CTest passed in the standard and opt-in builds. The native signal tests passed on both. The experimental plug-in passed Pedalboard and all 47 VST3 validator checks. The new source tests exercise isolated contact variants, energy recovery, upper partial retention and carrier attenuation. Timing figures above describe the previous build. Do not infer low-buffer acceptance for this version.

The local full-phrase session has six singers, two per register, 50% and 75% of each texture, six repeats and six identical pairs. The maximum within-case loudness spread was 0.030 LU and the highest matched true peak was −1.50 dBTP. Some singers have been heard before. Use the session for independent feedback on this revision and reserve new voices for final acceptance. The largest pitch warning at 75% was 260 ms on Growl. At the same timestamp the standard plug-in also reported 260 ms. One impulse flag on Growl at 10.902 s repeats the warning from the third pass. No independent votes have been collected.

## Fifth pass on vowel texture and short accents

The Striking and Growl experiments are selectable in the offline probe. Run `tests/voice_trials.py` with the human input paths, a fresh output directory and the following options to compare it to pass four. This is separate from the VST3.

```text
--probe build/vocal12/whisky-and-cigars-probe.exe --against candidate --variant surge --effect striking --depth 50 --depth 75 --match-residual
```

All listening here uses previously heard human voices. I randomized the side assignment, saved preferences before revealing the order and used dry, A and B in sequence. These are short development comparisons by one assistant. The tests of one named effect do not measure identification. I also made choices on identical pairs. Treat small differences as inconclusive. The [acceptance criteria](AUTHENTICITY_PLAN.md) still require new singers and independent review.

### What did not work

- I listened to the eight local CVT anchors again. I recognized the eight examples and two repeats in shuffled order. The voices and phrases are familiar. This does not demonstrate general recognition of the techniques. The EMVD Singing Scream and Clear Death Growl alternatives have related clean performances by the same singers, but too much pitch or timbre change for this target.
- In the male distortion anchor the energy more than 32 Hz from the nearest harmonic in the 1–4 kHz band rose from about −25 to −13 dB relative to total 65 Hz–9 kHz power. The energy below 1 kHz stayed near −5 dB. These are medians of 60 ms Hann windows over 200 ms starting at 0.6 and 1.6 seconds. A direct increase in nonlinear excitation sounded abrasive and lost all 14 Rasp and Growl comparisons. A second version with alternating excitation and delayed residuals won four, lost five and tied five. It triggered a 2.47 second pitch discrepancy on a high Rasp phrase. Two Rasp timing variations each won three, lost three and tied once.
- A strong alternation during Creaking won four and tied four but produced substantial octave flags. A weaker, shorter version tied in nine of twelve comparisons. One of two identical pairs drew a preference. On a high phrase with the short attack a 600 ms pitch discrepancy included 320 ms of unchanged audio windows. The longest uninterrupted discrepancy with changed audio in each window was 240 ms on that take. See the [voice lab](../docs/voice-lab.md) for the diagnostic. Keep the existing attack.

### Striking Rattle

In a sustained part of the male CVT Rattle, prominent envelope motion slowed from around 100 to 80 Hz. In the corresponding female example it was much less regular. The examples do not label our two characters. In `surge`, a fast estimate of vocal effort overtakes a slower one, accelerating Striking contacts temporarily. The timing relaxes as the note settles. The nominal ceiling moves towards 0.268 times the tracked pitch during the surge. Individual intervals still vary. Melodic keeps the previous timing. Tests cover charge, decay and isolation from the other controls.

At matched residual energy, an earlier unrestricted version won six, lost one and tied three comparisons at a reference depth of 75%. At 50% the result was two wins, three losses and five ties. The high phrase around 5.4 s triggered a 490 ms warning at 75% with the tracker following 80 Hz against a lead near 240 Hz. With the new ceiling the longest warning on that take fell to 110 ms. The middle phrase went from 10 to 120 ms. In ten new comparisons at 75% the limited prototype won four, lost two and tied four. I tied both repeats consistently but preferred a side on one identical pair. Additional smoothing failed both identical controls. These are exploratory results, not a basis for a change to the default sound.

### Short identification check

The separate probe session compared the baseline to the experimental model with Striking surge on the first 3.8 seconds of low9 and high22. Full phrases were level matched, with 75% reference settings and 46–80% candidate settings selected by residual energy. All textures except Striking use their fourth-pass processing. I scored before revealing the key. These two singers are development voices.

| Texture | Correct identification | Reference median | Trial median |
| --- | ---: | ---: | ---: |
| Rasp | 1/2 | 6.5 | 6 |
| Growl | 2/2 | 7 | 6 |
| Creaking | 1/2 | 6 | 6.5 |
| Melodic Rattle | 1/2 | 5.5 | 5.5 |
| Striking Rattle | 1/2 | 5.5 | 5.5 |

The identical pair tied. I repeated the preference but changed the label on the repeated trial. I swapped the two Rattle characters on the low voice. The medians include failed identifications. A misidentified Creaking trial drew a preference for the candidate. With the identification requirement, there were no valid wins.

At a reference depth of 50% the residual match selected 33–53% on the candidate. Only one of the ten labels was correct. Raw candidate medians in table order were 5, 5.5, 5.5, 5 and 5.5. The single correctly identified case tied, as did the identical pair. I changed the label on the repeat again. The lack of reliable identification rules out an acceptance claim at either depth.

### Dry detection control

I then randomized dry versus processed order separately for each side of the same two short sessions. I attempted to identify the processed take or call a tie without seeing the order. I included four dry–dry pairs per session. At 50% I correctly chose the processed side on 7/10 baseline and 5/10 experimental pairs. At 75% I got 3/10 baseline and 4/10 experimental pairs right. I called a tie on only one of eight dry–dry pairs in total. The same voices and excerpts recurred throughout. These results disqualify my preferences as evidence for promotion. They do not establish that the renders are indistinguishable to a human listener. Preserve the controls and collect independent responses before using the scores to tune small differences.

### Warmer Growl

Use `--against candidate --variant warm --effect growl` for the fourth-pass comparison or `--against baseline` for the standard engine. This experiment reinforces the vowel between the existing low and mid poles while attenuating the top of the added signal. The pitch notch still applies to the change only. It can reduce the buzz but can also make the roll less apparent.

At similar residual energy, I preferred the darker variant seven times against the fourth pass at 75%, with one loss and two ties. At 50% it won five with three ties. I chose a side on three of four identical controls across these two sessions. A full-depth technical check on the held Ah retained 93% median harmonic power and reached 190 ms of uninterrupted longer-period dominance. On the middle phrase the longest Praat warning at 75% increased from 10 to 120 ms.

Against the standard engine I compared the first 3.2 seconds of four EMVD lyrics takes and the high U, using whole-phrase residual matching. At 50% the medians were 6 for both. One win, one loss and two ties were matched for perceived strength. The remaining trial was too faint to identify. At 75% the reference median was 7 and the warmer median was 6, with two wins and three losses. The high U was a win at both depths. I repeated one preference consistently but failed the identical control. The effect name was known for this comparison.

Windows x64 CTest and native VST3 signal tests passed in both builds. The experimental plug-in passed the Pedalboard signal tests and 47 validator checks. The extra probe options are disabled in both plug-ins. These checks cover signal behavior, not independent ratings or a Cubase session with the trial variants.

## Sixth pass on the Growl pulse

**Decision.** Keep `balance` in the offline probe. The regular plug-in and the opt-in VST3 still use their previous sounds. The aim was to transfer some pulsation from the upper harmonics to the vowel on higher notes. The new branch fades in between three and 4.15 times the nominal free roll rate. It reuses the existing low-pass signal, follows the dry pitch and leaves the clock alone. It adds no new host control.

### Reproduce the measurement

```powershell
python research/vocal_probe.py build/vocal12/whisky-and-cigars-probe.exe research/references/emvd/Singer22_ClearVoice_High_u.wav research/references/emvd/Singer3_ClearVoice_High_a.wav research/references/emvd/Singer14_ClearVoice_Mid_i.wav examples/input/ahh.wav --growl 75 --variant candidate --variant balance --pulse-at 0.75 --out build/growl-pulse
```

The optional `--pulse-at` selects a 250 ms window starting at the given time in seconds. Band-pass each recording, take the magnitude of the analytic signal and resample each envelope to 1 kHz. Normalize each by its Hann-weighted mean. Select the same frequency for all bands by summing squared modulation depth between 32 and 103 Hz. The four depth columns give sinusoidal amplitude relative to mean envelope, stored as ratios. Ignore bands more than 60 dB down. A strong harmonic beating pattern can also create a peak. The depth measures neither the tissue involved nor authenticity. The controls include silence and a 25% modulation at 55 Hz.

| Take | Peak Hz | 85–870 Hz | 900–1950 Hz | 2–3.8 kHz | 3.9–7.5 kHz |
| --- | ---: | ---: | ---: | ---: | ---: |
| CVT Growl M at 0.75 s | 87 | 22% | 12% | 30% | 26% |
| CVT Growl F at 1.80 s | 56 | 25% | 17% | 10% | 45% |
| High U at 0.75 s, candidate → balance | 54 | 9 → 24% | 30 → 24% | 58 → 35% | 62 → 34% |
| High A | 56 | 5 → 20% | 17 → 19% | 36 → 26% | 40 → 25% |
| Middle I | 54 → 55 | 11 → 21% | 48 → 41% | 50 → 40% | 55 → 43% |
| Ah | 54 | 13 → 13% | 24 → 24% | 43 → 43% | 51 → 51% |

The CVT rows use the local level-matched stereo WAVs averaged to mono and resampled to 48 kHz. The probe rows use 75% Growl with Auto off at 0.75 s. These short windows are from different performances. Their energy distributions and level of effort differ.

### Private blind comparisons

I compared five human takes at 50% and 75% reference depth with `--against baseline --variant balance --effect growl --match-residual`. The inputs were Singer 14 Mid I and lyrics, Singer 22 High U and lyrics, and Singer 3 High lyrics. The maximum full-phrase residual mismatch was below 0.236 dB. I heard 3.3 seconds from each end, stopping 250 ms before the file ended. The vowel excerpts overlap. I knew the texture, randomized the order and saved the votes before looking at the assignment.

| Reference depth | Reference median | Balance median | Wins / losses / ties at equal strength | Excluded |
| --- | ---: | ---: | --- | --- |
| 50% | 5 | 6 | 2 / 0 / 2 | One unclear middle phrase |
| 75% | 6 | 6 | 1 / 0 / 3 | One mismatch in perceived strength |

The wins came from the high U twice and the mid I once. The repeated pair agreed and the identical pair tied. These were reused development singers with no low register in the listening set. The earlier failed listening controls still limit confidence. On the mid phrase at 100%, a 120 ms warning began at 8.71 s. The dry pitch path jumped from 206 to 103 Hz while the wet path continued near 206 Hz. In both signals the strong peaks remained near 208, 413 and 621 Hz. I heard no octave jump.

I also tried rotating the upper partials for Rasp, slowing and accenting the two Rattle characters separately and delaying the onset of a creaky vowel briefly. The Rasp version won two of ten comparisons and lost three. The Rattle experiment failed both identical controls. The Creaking version lost one comparison and tied seven. None are retained.

### Technical scope and remaining evidence

The 96 offline stress renders covered eight human takes, original levels and −3 dBFS peak inputs, Auto at 0, 50 and 100%, full Growl and a blend of 58% Rasp, 41% Growl, 68% Creaking and 43% Melodic. Across those renders the maximum true peak was −1.04 dBTP, the longest pitch warning was 120 ms and the impulse detector flagged no events. These are checks on the 48 kHz probe. They cannot exclude audible artifacts. Windows x64 CTest and native signal tests passed in the regular and experimental builds. The experimental VST3 also passed Pedalboard and all 47 validator checks. The new balance branch remains disabled in both VST3s.

All 25 local EMVD singers with clear lyrics have appeared in earlier tests. I verified the original file hashes against trial keys for 24 singers and the phrase-motion manifest for the remaining singer. A different vowel by the same person cannot supply an unseen singer. For acceptance, reserve at least six new singers before further tuning, two per register. Keep recordings, source identities and response files outside version control. The local `build/held-out` folder is ignored. Prefer isolated, unprocessed singing and paired natural performances where possible. Collect independent votes from an experienced singer and an engineer. The two short sessions and the new Growl comparison are development checks only.
