# Audio inspection

Use the native VST3 host for signal checks and the offline probe to inspect the output limiter. Keep captures and reports under ignored `build/` directories. They include private singing, source names and listening copies. Use new output directories for each run. Keep the two VST3 builds in separate folders.

## Reproduce a comparison

The platform workflow runs `python tests/test_audio_faults.py` with NumPy, SciPy and the bundled Ah. The existing `tests/check_vst.py` also screens six actual plug-in renders of that vowel for clicks, dropouts, flat peaks, leakage into silence and overloads.

For a local report install `python -m pip install -r research/requirements-analysis.txt praat-parselmouth==0.4.7` in the analysis environment. Build the [plug-in](../README.md) and [native host](../tests/host/CMakeLists.txt) for the same architecture. The Windows example uses an articulation baseline and a candidate configured with `WHISKY_AND_CIGARS_REBOUND=ON` and `BUILD_TESTING=ON`. Adjust paths, architecture and `--variant` to match the build. Use `--previous-version` for an earlier plug-in version.

```powershell
cmake -S tests/host -B build/ci-test-host -A x64 -DVST3_SDK:PATH=C:/path/to/vst3sdk
cmake --build build/ci-test-host --config Release --target whisky-and-cigars-host
cmake --build build/rebound --config Release --target whisky-and-cigars-probe
python tests/audio_capture.py --host build/ci-test-host/Release/whisky-and-cigars-host.exe --arch x86_64-win --bundle build/rebound/bin/whisky-and-cigars.vst3 --baseline build/contact/bin/whisky-and-cigars.vst3 --probe build/rebound/whisky-and-cigars-probe.exe --variant rebound --out build/check-takes examples/input/ahh.wav
python tests/audio_quality.py build/check-takes --out build/check-report
```

Append paths to mono 48 kHz WAV files with at least one second of singing. The default checks Rasp, Growl, Creaking, Melodic Rattle and Striking Rattle at 100% individually. Repeat `--effect` to restrict the list. Use `--depth 35` for another pass. Automation always exercises the full range. To compare more recordings from the same binaries and depth, append `--additional build/more-takes` to the report command. Optionally add `--cvt build/cvt-comparison` for A_Creaking, B_Distortion, C_Rattle and D_Growl with _M.wav and _F.wav suffixes. Only spectral summaries of those references appear in the report.

The capture checks dry identity at 96 samples of latency at 48 kHz. The probe must agree with the plug-in within 1e-6. Capture hashes identify the binaries and sources. Automation uses a loud one-second vocal at −3 dBFS, a 200 ms cut and a repeat at 44.1, 48 and 96 kHz. It compares simultaneous changes, a ramp and bypass in a fixed-block reference with queued events at 32, 127, 1024 and mixed block sizes. The report stores the largest sample difference per configuration.

## Read the results

Open `index.html` beside its WAV files. Select an event to loop it. Switch between Current, Dry, Previous, Before limiter and Residual. Automation has only Current, Dry and Residual. The latter subtracts a least-squares scaled dry signal. Listening copies aim for −23 LUFS with common interpolated peak headroom and at most +18 dB residual gain. The plots and measurements use original levels. See `events.csv` for time, sample, wet minus dry at that sample and distance to automation, and `metrics.json` for the individual measurements.

* Click detection uses the aligned wet minus dry signal. Where available, it subtracts only the independently reconstructed output limiter correction. It combines local high-frequency outliers, prediction error and pulse shape checks. It clusters nearby candidates within 2 ms. Filter edges, limiter transients and automation peaks without a limiter trace stay visible for review.
* Check the dry peak before attributing an overload to processing. The 4× interpolated peak is an estimate. Flat tops below full scale, zero gaps, steps at automation changes and output in digital silence are checked separately. The first 10 ms after a cut are marked as tail, and the final 3 ms before re-entry are excluded from the pause test.
* The 1× and 4× comparisons measure the output knee correction against 8× in a 500 ms window near its largest change, relative to dry energy from 80 Hz to 16 kHz. This only tests the final knee. The 4–9.5 kHz residual, gain compression and 32–95 Hz sidebands help locate changes in texture. They cannot establish the presence of aliasing or rate naturalness.
* Inspect pitch flags longer than 350 ms with more than 50 cents deviation or lost voicing. A change in the strength of alternating pulses can cause an octave tracking error. Listen to the matched tracks and check the harmonic spacing.

The report exits nonzero after writing results if any alert fires or a required calibration group misses 99%. Review points alone do not fail it. A quiet report cannot rule out band-limited clicks, distortion within the voice band or an unnatural sound.

## Sensitivity

Calibration injects faults in memory after processing into the last selected steady effect per input (default Striking). It tests up to 60 active positions per file with both polarities. One-sample impulses, decaying steps and 12-sample Hann pulses use nominal −30, −45 and −60 dBFS. The −60 dBFS tests are diagnostic. The 1 ms zero gaps are required. Matching allows 12 samples before to 48 after each target and excludes existing flags. See `calibration.csv` for counts and seed. The aggregate target applies to each required shape and level independently. Keep additional voices aside when tuning and check their individual results. For a separate Striking calibration use `python tests/calibrate_audio.py build/check-takes --out build/recheck.csv --seed 90211`.

Use unmodified renders for false alarm review. Count click flags per minute separately from limiter and boundary events. Without independently labeled defects this rate measures review workload, not precision.
