# Rasp pulse comparison

This is a development study for issues [#18](https://github.com/johannhartmann/whisky-and-cigars/issues/18), [#19](https://github.com/johannhartmann/whisky-and-cigars/issues/19), [#16](https://github.com/johannhartmann/whisky-and-cigars/issues/16), [#17](https://github.com/johannhartmann/whisky-and-cigars/issues/17) and [#9](https://github.com/johannhartmann/whisky-and-cigars/issues/9). Keep the release default. The opt-in model uses the coupled phonation experiment for Growl, Creaking and Rattle. Its Rasp comparison anchor is the earlier wide `candidate`.

## Reproduction

Use a fresh build directory and the Python environments for the voice lab, including matplotlib. The examples below use Windows executable names and local, authorized singing. Keep the originals, hashes, WAVs and assignment keys private. Choose a new output directory for each session.

```powershell
cmake -S . -B build/body -G Ninja -DCMAKE_BUILD_TYPE=Release -DWHISKY_AND_CIGARS_PULSE_BODY=ON -DBUILD_TESTING=ON
cmake --build build/body --target all whisky-and-cigars-probe
ctest --test-dir build/body --output-on-failure
$probe = "build/body/whisky-and-cigars-probe.exe"
python tests/check_vst.py build/body/bin/whisky-and-cigars.vst3 --vocal-model
python research/check_pulses.py $probe build/body/pulses.png
python research/pulse_lab.py $probe --neutral build/cvt-comparison/B_Distortion_M.wav build/cvt-comparison/B_Distortion_F.wav --out build/transparency
$voices = (Get-ChildItem build/vocal12/inputs/*.wav).FullName
python research/pulse_lab.py $probe @voices --trace --out build/pulses
python tests/voice_trials.py @voices --probe $probe --against candidate --variant pulse-body --effect rasp --depth 55 --match-residual --out build/body-listen
```

Append `--host PATH --arch x86_64-win` to the VST3 test for the native Windows x64 host. Use the unmodified host sample rate of 48 kHz for the probe. Its wide path delays by 66 samples. The VST3 pads to the existing 96 samples. The probe compensates latency on output. The 24 kHz trace starts 16 host samples earlier to account for the final interpolation filter.

## Transparent carrier

A first pass records the dry-derived excitation, time-aligned speech and the error of the reference lattice. A second pass feeds the original excitation plus an offline change into that lattice. Its output replaces the corresponding band in the delayed dry signal. The dry complement and sample-rate converters are common. The diagnostic uses the actual synthesis output with an identity transform, even with zero knob depth. The runner checks that pitch, cycle, gate, excitation and speech match sample by sample between passes. Only the offline harness reads or writes files.

At 55% Rasp on the analysis pass, the identity replay on the two CVT Distortion examples, a rough held EMVD vowel and a rough sung phrase produced full-band error between −133.3 and −131.9 dB relative to dry. The worst 20 ms internal-band error was below −112 dB among windows within 40 dB of the loudest window. Six shuffled excerpt pairs including a repeat and an identical pair all sounded tied. The extreme takes were stress material only. This check does not exclude tracking failures during active processing.

## Pulse and valve comparisons

* **Depth and shape.** Split cycles halfway between estimated closures. Exclude incomplete cycles and those more than 18% from the initial period estimate. Seed 42 supplies a bounded, slightly anticorrelated sequence scaled by mean squared voicing confidence. Depth applies one scalar per original cycle. Shape emphasizes the closing flank with a symmetric difference at 8% of the period and subtracts a tapered complex H1 projection of the change. The analysis is offline and uses future samples. Neither arm changes landmarks. The projection preserves H1 of the excitation up to numerical error. A time-varying filter and human pitch perception need separate checks.
* **Fixed and moving gap.** Use the absolute leaky flow proxy divided by itself plus local RMS and weighted by dry effort. Pass the area through a series restriction. A damped 113 Hz response to changes in pressure and squared speed drives the moving gap, bounded to 0.035–1. Both use the same flow derivative term and slow compensation. The gap is dimensionless. No noise or independent audio oscillator enters either arm. The fixed gap of 0.279 was chosen after a pilot at 0.28. The mean transmission mismatch was below 0.009 across the eight inputs. `quiet` removes the candidate's air separately.
* **Recovery.** Smooth the control over five pulses with a stronger weight on neighboring cycles at higher pitch, then apply a tapered pulse window. The offline blend adds some valve movement. The real-time version uses causal pulse memory. It never needs a future cycle or a second synthesis lattice.

The steady-to-glide diagnostic measured 338 reliable cycles, 3.25 cents median absolute landmark error and less than 1e-8 absolute H1 error in the shape change. At zero depth both active arms and both valve arms reproduced the neutral output. On human singing, the high sustained ending triggered a 2220 ms pitch warning with the projected shape and 720 ms with scalar depth. Grouped recovery reduced this to 30 ms. The longest flag on the soft take went from 390 ms for scalar depth to 10 ms for grouped recovery. A flag means more than 50 cents disagreement or loss of the tracked voice. It does not establish a perceived octave error.

The eight inputs were Ah, Soft, Freestyle, three lyric takes in different registers and two high held vowels /a/ and /u/. The second run fitted effect energy orthogonal to the dry waveform to the 55% candidate, then matched full files within 0.2 LU with at least 1 dB estimated peak headroom. There were no detected spikes or clipped samples. The listener heard randomized 16 kHz excerpts, 1.75 s per side, starting at 2.45 s on longer phrases and 0.25 s on the short clips. In 10 pulse pairs, the four directional choices favored depth. The repeated Ah changed from a choice to a tie. In 26 valve pairs there was no clear preference at comparable strength. Several softer alternatives barely registered as rough. The Soft excerpt included a breath and was especially uninformative. The 18 recovery comparisons were mixed. None justify a release change.

## GlassVoice diagnostic

Use a disposable checkout of [GlassVoice at a7cc8ba](https://github.com/nicholaslocascio/glassvoice/tree/a7cc8ba8c6f3e877e1530833330608328ddb35ae). Only the measurement uses Rust. Keep the synthetic traces out of listening sets. The script makes a separate copy of the two crates, disables the ventricular wake contribution and records area, restriction, flow and gap. The other added jets and shimmer are off. See the Rust driver for the full control list.

```powershell
python research/glass_measure.py build/glassvoice build/glass-study
cargo run --release --manifest-path build/glass-study/Cargo.toml --bin measure -- build/glass-study
python research/glass_results.py build/glass-study
```

The 24 runs use paired open, repeated open, 55% and 90% adduction with the same drive, initial state and seed. All six repeated opens were byte-identical. Use the maximum closing velocity of true-fold area for alignment. The CSV separates attack, steady portion and glide. The H2 phase is relative to H1. Flow RMS excludes DC. Off-grid energy on a glide also includes pitch motion.

| Strong setting, steady | Actual Hz | Transmission at peak area | Transmission at 20–40% area | Half-frequency power vs H1 |
|---|---:|---:|---:|---:|
| Low /a/ | 172 | 0.74 | 0.96 | −69 dB |
| Low /u/ | 174 | 0.67 | 0.94 | −87 dB |
| Mid /a/ | 202 | 0.74 | 0.94 | −46 dB |
| Mid /u/ | 203 | 0.69 | 0.95 | −55 dB |
| High /a/ | 291 | 0.83 | 0.97 | −59 dB |
| High /u/ | 270 | 0.72 | 0.95 | −92 dB |

The restriction attenuated the largest openings more than their shoulders, including on high /u/. The effect on the radiated harmonics changed with vowel and register. This supports testing variable pulse depth without forcing a half-frequency tone. It does not establish a universal contact law or an audible preference. No separately reserved simulator conditions were used to validate a fitted model.

## Listening and iterations

1. An isolated causal pulse window sounded uneven on a held vowel. At full Rasp, the largest high-register warning was 950 ms and Soft reached 580 ms.
2. Reducing the maximum modulation brought these to 90 and 10 ms. At matched intensity the six development preferences were 3 for the new version, 2 for the previous candidate and one tie. The repeat reversed. The identical pair tied.
3. More closure edge and reduced alternation helped the low and soft excerpts. The candidate won three, with a tie on Freestyle. The repeat and identical control were consistent. The 260 ms Ah warning at 0.44 s still had its strongest spectral peak at 167 Hz, matching dry. There was audible flutter at full depth. Thirty settings across six native-host takes were sample-identical to the probe after latency compensation.
4. The retained experiment blends the grouped pulse into the candidate excitation ahead of a single synthesis lattice, with less intervention on high and high-effort notes. There is no new user control.

### Last comparison

I listened to all eight randomized trials covering the full takes in sequential pieces of up to 5.13 seconds. Each piece contained the dry reference followed by A and B. The source exports were 48 kHz and playback copies were 16 kHz. The nominal candidate setting was 55% with Auto off. The largest dry-orthogonal residual mismatch was 0.26 dB, loudness span below 0.01 LU and maximum estimated true peak −4.74 dBTP or lower. Perceived strength was difficult to separate from naturalness on Soft and the high ending.

| Input | First scored preference | Longest 100% warning in the new model |
|---|---|---:|
| Ah | Grouped mixture | 160 ms |
| Soft | Tie | 40 ms |
| Low lyrics | Grouped mixture | 30 ms |
| High lyrics | Tie | 10 ms |
| Middle lyrics | Previous candidate | 60 ms |
| Freestyle | Previous candidate | 40 ms |

The identical low-voice trial got a directional vote and the repeated middle phrase tied. Discard the ranking for promotion. The grain followed the low vowel well at moderate depth. At full depth the sustained Ah still fluttered near 0.54–0.70 s. I heard no sustained separate bass note. The high ending stayed pitched but could sound more like a steady buzz than irregular contact. The softer effect was sometimes hard to hear. No clear win for the moving valve or the H1-projected shape.

The last Windows x64 build passed three CTests, all 47 Steinberg checks, native host and Pedalboard VST3 signal tests. DPF printed component lifetime warnings on teardown in both the earlier and experimental runs. Check unloading separately before release. At 100% Rasp the native Ah test reported 0.300 relative residual, 0.934 median carrier fraction and 90 ms longest double/triple-period run. Its lock criterion differs from the pitch warning above. All 30 new host excerpts matched the latency-compensated probe sample for sample (dry, 35%, 75%, 100%, and a blend). No spikes or clipped samples were detected in the six full takes at 55% or 100%. The remaining platform tests, ten-minute timing test and Cubase session were not run for this experiment.

These are development judgments from one assistant on previously used singers. Repeated comparisons on these takes cannot establish authenticity or replace independent assessment of new singers. Reserve new voices before further fitting.
