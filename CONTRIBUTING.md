# Development and regression tests

First of all [Build instructions](README.md) and the [Sound targets](concept.md) Reading. For its own contributions, MIT applies. Do not check in reference recordings, access data, private bounces or project files.

## Native sample on Windows x64

The SDK is only required for validator and test host. Execute the following commands in the project root. For an existing SDK checkout, cloning and checkout are eliminated.

```powershell
git clone --no-checkout https://github.com/steinbergmedia/vst3sdk.git build/sdk
git -C build/sdk checkout 3cdf9ca5d1f5b1b21e0a86832aa4abe55607bd96
git -C build/sdk submodule update --init --depth 1 base cmake pluginterfaces public.sdk
cmake -S tests/host -B build/host -A x64 "-DVST3_SDK:PATH=$PWD/build/sdk"
cmake --build build/host --config Release --target rasp-host validator
$validator = (Get-ChildItem build/host -Filter validator.exe -Recurse -File | Select-Object -First 1).FullName
$bundle = (Resolve-Path build/win/bin/Rasp.vst3).Path
$probe = (Resolve-Path build/host/Release/rasp-host.exe).Path
& $validator $bundle
python scripts/check_pe.py x86_64 "$bundle/Contents/x86_64-win/Rasp.vst3" $probe $validator
python -m pip install numpy scipy pedalboard==0.9.26
python tests/check_vst.py $bundle --host $probe --arch x86_64-win
python tests/editor.py $bundle $probe
python tests/check_vst.py $bundle
./build/win/Release/rasp-modern.exe --paced
```

The native way requires only NumPy and SciPy. For macOS and Windows Arm the architectural variants of [CI](.github/workflows/build.yml) use them. The test host renders twice with reloaded module. He writes undelay-corrected mono Float32 including latency runoff, the state and JSON. The event file contains sample position, VST3-ID and normalized value, ascending sorted per row. If the block size is positive, the host shares the block of events. If negative, such as: `-1024` He passes the points directly to the VST3 queues in blocks of 1024 frames. The comparison checks target values from the respective offset including bypass, simultaneous changes and several points per parameter. The smoothing is in the DSP.

With `RASP_MIXED_BLOCKS=1` The host changes continuously between 32, 127, 1024, 1, 93, 64, 511, 3 and 240 frames, limited by the selected maximum size. `RASP_OFFLINE=1` Sets both VST3 preparation and process calls to offline mode. `check_vst.py` sets these options only for the respective comparison runs.

```text
rasp-host Rasp.vst3 input.f32 output.f32 48000 127 events.txt -
```

For the second pass, instead of the hyphen, a stored `output.f32.state` loaded. The sample under Windows uses with `RASP_EDITOR_TEST=1` Three additional window sizes. For continuous running, the 64-sample period is tested against the measured wall time of the DSP. The separate statement schedule_late includes the wake-up latency of the operating system. Neither measurement replaces an audio interface test.

### Ten minutes in the Windows host

The mode `--paced` Loads the VST3 once, repeats a dry mono Float32 file at 48 kHz and changes all six sound parameters per block. Only run on a computer with the local auditory samples. For the preparation of the input file, additional soundfile is required.

```powershell
python tests/pace_input.py
& $probe $bundle build/vocals.f32 build/pace 48000 64 --paced 600
```

`build/pace.json` It's called the loaded module. `build/pace.csv` logged block number, start deviation from the target in microseconds, time in `process()` and cycles of the thread. The latter are a diagnostic value and cannot be converted directly into time when the CPU clock is variable. `process_overruns` counts calls over 1333,33 μs. `start_late` and `finish_late` counting blocks whose start, or end already after the next setpoint limit. If exceeded, the program provides an error status. MMCSS and a high-definition Windows timer do not replace an ASIO driver. Evaluate the allocation counter of the separate DSP test independently.

### ASIO on Windows x64

For the local test host, the [PortAudio header](https://github.com/PortAudio/portaudio/tree/v19.7.0/include) and the ASIO-capable PortAudio-DLL from the [Windows Wheel by sounddevice](https://python-sounddevice.readthedocs.io/en/0.5.3/installation.html). Both remain outside of Rasp and the delivery packages. The normal build without `PORTAUDIO_INCLUDE_DIR` Does not need these files.

First, prepare the SDK host and the vocal file as above. Only use an actual ASIO output. The driver must support the desired block size and 48 kHz. During the test, the device may be occupied for other applications. The test host outputs only digital silence and does not open an input.

```powershell
python -m pip install --only-binary=:all: --no-deps --target build/portaudio sounddevice==0.5.3
foreach ($file in 'portaudio.h','pa_asio.h') {
    Invoke-WebRequest "https://raw.githubusercontent.com/PortAudio/portaudio/v19.7.0/include/$file" -OutFile "build/portaudio/$file"
}
cmake -S tests/host -B build/host "-DPORTAUDIO_INCLUDE_DIR:PATH=$PWD/build/portaudio"
cmake --build build/host --config Release --target rasp-host
$env:RASP_PA_DLL = (Resolve-Path build/portaudio/_sounddevice_data/portaudio-binaries/libportaudio64bit-asio.dll).Path
$env:RASP_ASIO_DRIVER = 'ASIO4ALL v2'
& $probe $bundle build/vocals.f32 build/asio-short 48000 64 --asio 5
if ($LASTEXITCODE) { throw 'ASIO short probe failed' }
& $probe $bundle build/vocals.f32 build/asio-long 48000 64 --asio 600
```

PortAudio determines the callback size based on the driver. The host does not request a subdivision into smaller software blocks and cancels if the callback size differs. The CSV contains the distance to the previous callback, the measured time in the plug-in, the time in the test callback and the PortAudio status bits. Reported drops, not finite values, a mute internal render or exceedances of the calculation budget lead to an error status. Longer intervals between calls are counted separately. Whether an analogue output works uninterruptedly, can not be determined with the intentionally mute stream.

Playing with the same test host `& $probe $bundle build/vocals.f32 build/replay 48000 64 --replay 395` the first 395 seconds without audio output and without waiting times. A conspicuous block can thus be examined with identical input, automation and history. For an update test in an isolated folder `./tests/install.ps1 -Bundle $bundle -Previous build/baseline/Rasp.vst3 -Installer ./scripts/install.ps1` use them.

To compare the ten minutes, create a second CSV with exactly the same input file, the same module and the same block size. The program checks modulus metadata, block sequence and runtime. Log the input hash separately.

```powershell
Get-FileHash build/vocals.f32
& $probe $bundle build/vocals.f32 build/replay-long 48000 64 --replay 600
python tests/asio_report.py build/asio-long.csv build/replay-long.csv --frames 64 --seconds 600
```

The two cycle queries enclose the time window of `process()`. The column `callback_us` It also includes diagnostics. `cpu_before` and `cpu_after` Report the logic processor at the two measurement points. A change is visible, an interruption on the same core remains possible. The evaluation lists the ten slowest callbacks and the calculation values at the same point in the replay. Deadline violations and reported dropouts remain errors, even if they are not repeated in the replay.

For the comparison on Windows with a processor group, only the test host can take CPU 0 from its processor mask. Run the second run with normal mask and the same input. The setting does not change Cubase or the plug-in. Evaluate both CSV files individually with the full replay. Contained in JSON `per_cpu` after the logical processor **ahead** the call together. The 500 μs limit is used to search for outliers. The actual deadline remains the block duration.

```powershell
try {
    $env:RASP_TEST_EXCLUDE_CPU0 = '1'
    & $probe $bundle build/vocals.f32 build/asio-exclude0 48000 64 --asio 600
} finally {
    $env:RASP_TEST_EXCLUDE_CPU0 = $null
}
& $probe $bundle build/vocals.f32 build/asio-normal 48000 64 --asio 600
python tests/asio_report.py build/asio-exclude0.csv build/replay-long.csv
python tests/asio_report.py build/asio-normal.csv build/replay-long.csv
```

For a separate control measurement with the same input, buffer size and automation preparation, the test host can start without VST3. The fixed computing task of 192 multiplications with addition per sample replaces the call of the plug-in. The wildcard `-` prevents confusion with a bundle. The result is a CSV with the column `control_us` and no modulus metadata. Record the checks separately, even if the check already misses a deadline.

```powershell
& $probe - build/vocals.f32 build/control 48000 64 --asio-control 600
& $probe $bundle build/vocals.f32 build/with-plugin 48000 64 --asio 600
& $probe $bundle build/vocals.f32 build/replay 48000 64 --replay 600
python tests/asio_report.py build/control.csv --control
python tests/asio_report.py build/with-plugin.csv build/replay.csv
```

### Re-examination of audio files

Set `$before` and `$after` to the two unpacked bundle paths. Use the same input from `pace_input.py`. The test automates six controls every 64 samples and compares the full latency-compensated Float32 renders.

```powershell
python tests/compare_automation.py $probe $before $after build/vocals.f32
```

In this comparison, only deviations up to 10⁻³⁶ are considered as rounding residues of the decaying filters. For intended sound changes, a new auditory comparison is necessary.

After editor or packaging changes, run `python tests/recheck_listening.py $bundle $probe build/listen092 build/recheck095.json` with a fresh report path. The script checks source and render hashes, preserves the blind assignments and compares every output sample after level matching to the original PCM24 renders. Create new pairs for intentional changes in sound.

### Release order

For Windows comparison, provide a short mono Float32 file and an empty event file. Each variant keeps the same module loaded, generates 256 instances consecutively, and measures the private memory of the host process every 16 passes. The line −1 stands for the time after release of the module.

```powershell
python -c "from pathlib import Path; p=Path('build'); (p/'short.f32').write_bytes((p/'vocals.f32').read_bytes()[:4096*4]); (p/'empty.txt').touch()"
try {
    foreach ($order in 'sdk','controller-first') {
        $env:RASP_LIFETIME_TEST = $order
        & $probe $bundle build/short.f32 "build/$order.f32" 48000 64 build/empty.txt - > "build/$order.csv" 2> "build/$order.log"
        if ($LASTEXITCODE) { throw "Probe failed for $order" }
    }
} finally {
    Remove-Item Env:RASP_LIFETIME_TEST -ErrorAction SilentlyContinue
}
Get-FileHash build/sdk.f32,build/controller-first.f32
```

In the local measurement of 0.9.1 with 4.096 samples of the sung Ah, there were 256 DPF hints to the edit controller with the normal release order of the Steinberg provider. If the host held the component until after the controller release, there was none. The last renders of both orders were byte-like. With SDK release order, host private bytes were 1,839,104 at baseline, 2,125,824 after 256 instances and 1,343,488 after unload. In the second round, it was 1,802,240, 1,949,696 and 1,380,352. The DPF adapter is in `terminate` the DSP instance is free and holds the component frame back when the controller reference is open until the factory is dismantled. This explains the warning of this SDK host. A causal connection with the individual hanger when terminating Cubase with 0.2.0 is not proven.

## Listening

with locally available [Phrases](research/PHRASE_MOTION.md) and the two of them [Rattle colours](research/RATTLE.md) Producer `python tests/listen.py $bundle $probe` under `build/listen` randomly arranged A/B pairs. In addition, Soundfile and Pyloudnorm are required. A common loudness adjustment is carried out per pair with a four-fold peak test. For listening `build/listen/index.html` Open locally and click on “Resolve” after the comparison. `python tests/listen_page.py` Update the page from the existing pairs. The recordings remain local.

For the three additional EMVD phrases and the original nine voices with dry comparison and pitch estimation markers in the local key:

```powershell
python -m pip install -r research/requirements-analysis.txt
python tests/voice_metrics.py build/limits091.json
python tests/holdout.py $bundle $probe --out build/audition
python tests/voice_metrics.py build/limits091.json --compare build/audition
```

The list of issues must be new. With `--held-only` Only the three additional voices will be issued. In `index.html` When listening to A or B, the time location, the criterion and a comment can be recorded. Before closing, back up the notes as a JSON file. The assignment is random and bound to the respective output directory. The fields `pitch.spots` in the local keys mark deviations over 50 cents in valid estimates. `lost` counts separately the digits with no longer reliably measurable pitch.

The calibration writes one-time per effect minimum and maximum from the nine previous offline references. It does not take into account either the plug-in or the three new takes. Measurements are carried out in tuned, approximately stationary 80 ms windows up to 2.8 kHz. The partials comprise ±18 Hz by multiples of the estimated root tone. For the additional movement, the energy 32 to 95 Hz of the respective next partial is detected after subtraction of a constantly scaled original voice. Both dB values relate to the partial energy of the dry input. Marked outside the observed areas `voice_metrics.json` the verification body. This is a listening guide and not evidence of a mistake.

## Analysis and foresight

The isolated test requires the local comparative material. It generates a private header variant only in the build directory. The comparison files are aligned with the dry entrance.

```powershell
cmake -S tests/variants -B build/variants -A x64
cmake --build build/variants --config Release
python tests/variants/measure.py build/variants/Release/variants.exe
```

## Error report

- Operating system, CPU and host architecture, DAW version, plug-in version, module path and checksum
- Sampling rate, block size, bus occupancy and control values
- New or loaded from an old project, smallest reproducible sequence of steps
- Expectation, observation, exact time point, output of CTest and Validator
- In the case of misfires, indicate additional real-time measurement and loading.

Before making a change, reproduce the error in a copy and complete a repeatable test.
