# Contributing to Whisky and Cigars

Start with the [developer guide](docs/development.md) and [sound targets](concept.md). Contributions to the project code are under the MIT license. Keep source recordings, private renders, sessions and signing material out of Git.

Use a short branch from main. Describe what changed and how to reproduce the result. List the tests you ran and any platforms you could not check. Include level-matched listening observations for sound changes and editor screenshots for visual changes. Run the hooks before opening a pull request.

## Native host on Windows x64

Build the [plug-in](README.md#build-from-source) first. Use an activated development environment and run these commands from the repository root. The SDK is only needed for the test host and validator. Reuse an existing checkout at the pinned revision if available.

```powershell
git clone --no-checkout https://github.com/steinbergmedia/vst3sdk.git build/sdk
git -C build/sdk checkout 3cdf9ca5d1f5b1b21e0a86832aa4abe55607bd96
git -C build/sdk submodule update --init --depth 1 base cmake pluginterfaces public.sdk
cmake -S tests/host -B build/host -A x64 "-DVST3_SDK:PATH=$PWD/build/sdk"
cmake --build build/host --config Release --target whisky-and-cigars-host-tests
$validator = (Get-ChildItem build/host -Filter validator.exe -Recurse -File | Select-Object -First 1).FullName
$bundle = (Resolve-Path build/win/bin/whisky-and-cigars.vst3).Path
$probe = (Resolve-Path build/host/Release/whisky-and-cigars-host.exe).Path
& $validator $bundle
python scripts/check_pe.py x86_64 "$bundle/Contents/x86_64-win/whisky-and-cigars.vst3" $probe $validator
python -m pip install numpy==2.3.5 scipy==1.17.0 pedalboard==0.9.26
python tests/check_vst.py $bundle --host $probe --arch x86_64-win
python tests/editor.py $bundle $probe
python tests/check_vst.py $bundle
./build/win/Release/whisky-and-cigars-modern.exe --paced
```

The native signal tests require NumPy and SciPy. Pedalboard provides a second host on supported platforms. For macOS and Windows Arm, see the [platform workflow](.github/workflows/platform.yml).

```text
whisky-and-cigars-host whisky-and-cigars.vst3 input.f32 output.f32 48000 127 events.txt -
```

The host writes mono Float32 including latency and tail, plus JSON and a state file. Pass a saved `output.f32.state` instead of `-` to recall it. Each event line contains a sample offset, VST3 parameter ID and normalized value in chronological order. A positive block size splits processing at event boundaries. A negative size such as `-1024` sends multiple points per block in the VST3 queues. Compare the outputs to verify sample offsets, simultaneous changes and bypass. The DSP smooths parameter changes.

`WHISKY_AND_CIGARS_MIXED_BLOCKS=1` cycles through 32, 127, 1024, 1, 93, 64, 511, 3 and 240 frames up to the configured maximum. `WHISKY_AND_CIGARS_OFFLINE=1` selects offline preparation and processing. The signal suite sets both options for the relevant comparisons. The Windows editor test uses `WHISKY_AND_CIGARS_EDITOR_TEST=1` for size checks.

### Ten minutes in the Windows host

Install `soundfile` and supply the local voice material for `pace_input.py`. The paced run loads the module once, loops the 48 kHz mono file and automates six controls every block.

```powershell
python tests/pace_input.py
& $probe $bundle build/vocals.f32 build/pace 48000 64 --paced 600
```

Check the loaded path in `build/pace.json`. The CSV records start deviation, processing time and thread cycles. Clock changes make cycle counts unsuitable as absolute times. At 64 frames the budget is 1,333.33 µs. Distinguish process overruns from late starts and finishes. The separate DSP allocation check and real audio driver test cover different failure modes.

### ASIO on Windows x64

The optional ASIO probe uses [PortAudio headers](https://github.com/PortAudio/portaudio/tree/v19.7.0/include) and the [sounddevice Windows wheel](https://python-sounddevice.readthedocs.io/en/0.5.3/installation.html). Both stay outside the plug-in. Use the SDK host and vocal file above. Replace the example driver name with a local ASIO output set to 48 kHz and the requested block size. The probe may reserve the device. It opens no input and outputs digital silence.

```powershell
python -m pip install --only-binary=:all: --no-deps --target build/portaudio sounddevice==0.5.3
foreach ($file in 'portaudio.h','pa_asio.h') {
    Invoke-WebRequest "https://raw.githubusercontent.com/PortAudio/portaudio/v19.7.0/include/$file" -OutFile "build/portaudio/$file"
}
cmake -S tests/host -B build/host "-DPORTAUDIO_INCLUDE_DIR:PATH=$PWD/build/portaudio"
cmake --build build/host --config Release --target whisky-and-cigars-host
$env:WHISKY_AND_CIGARS_PA_DLL = (Resolve-Path build/portaudio/_sounddevice_data/portaudio-binaries/libportaudio64bit-asio.dll).Path
$env:WHISKY_AND_CIGARS_ASIO_DRIVER = 'ASIO4ALL v2'
& $probe $bundle build/vocals.f32 build/asio-short 48000 64 --asio 5
if ($LASTEXITCODE) { throw 'ASIO short probe failed' }
& $probe $bundle build/vocals.f32 build/asio-long 48000 64 --asio 600
```

The probe rejects a different callback size, dropouts, non-finite samples, silent internal renders and processing overruns. The CSV records callback intervals, processing time, total callback time and driver status. A silent stream cannot verify the analogue output.

Replay the same input without audio or pacing to inspect a slow block with identical history. Use the same module, duration, buffer size and audio for both runs. Record the input hash separately.

```powershell
Get-FileHash build/vocals.f32
& $probe $bundle build/vocals.f32 build/replay-long 48000 64 --replay 600
python tests/asio_report.py build/asio-long.csv build/replay-long.csv --frames 64 --seconds 600
```

`callback_us` includes diagnostics. The two cycle readings surround processing. `cpu_before` and `cpu_after` can reveal a migration but cannot show preemption on the same core. The report compares the slowest callbacks against replay. A missed deadline still counts if it never recurs.

On a single Windows processor group, compare normal affinity with a run excluding CPU 0 in the test host only. The report groups `per_cpu` by the processor before the call. The 500 µs outlier threshold is independent of the block deadline.

```powershell
try {
    $env:WHISKY_AND_CIGARS_TEST_EXCLUDE_CPU0 = '1'
    & $probe $bundle build/vocals.f32 build/asio-exclude0 48000 64 --asio 600
} finally {
    $env:WHISKY_AND_CIGARS_TEST_EXCLUDE_CPU0 = $null
}
& $probe $bundle build/vocals.f32 build/asio-normal 48000 64 --asio 600
python tests/asio_report.py build/asio-exclude0.csv build/replay-long.csv
python tests/asio_report.py build/asio-normal.csv build/replay-long.csv
```

For a baseline, substitute 192 multiply-adds per sample for the plug-in. The control file has a `control_us` column and no module metadata. Keep it even if the baseline misses a deadline.

```powershell
& $probe - build/vocals.f32 build/control 48000 64 --asio-control 600
& $probe $bundle build/vocals.f32 build/with-plugin 48000 64 --asio 600
& $probe $bundle build/vocals.f32 build/replay 48000 64 --replay 600
python tests/asio_report.py build/control.csv --control
python tests/asio_report.py build/with-plugin.csv build/replay.csv
```

### Check audio after a non-DSP change

Point `$before` and `$after` at extracted bundles. The comparison automates six controls every 64 samples and checks the latency-aligned Float32 output. Only residual differences up to 10⁻³⁶ are tolerated.

```powershell
python tests/compare_automation.py $probe $before $after build/vocals.f32
```

For existing blind pairs, run `python tests/recheck_listening.py $bundle $probe build/listen092 build/recheck095.json` with your actual source directory and a fresh output path. This verifies hashes and compares level-matched samples against the PCM24 renders. Make fresh pairs after intentional changes to the sound.

For an isolated installation test use `./tests/install.ps1 -Bundle $bundle -Previous build/baseline/Rasp.vst3 -Installer ./scripts/install.ps1`.

### Release order

The Windows lifetime probe repeatedly creates 256 instances in one loaded module. It samples private memory every 16 iterations and once after unloading (row −1).

```powershell
python -c "from pathlib import Path; p=Path('build'); (p/'short.f32').write_bytes((p/'vocals.f32').read_bytes()[:4096*4]); (p/'empty.txt').touch()"
try {
    foreach ($order in 'sdk','controller-first') {
        $env:WHISKY_AND_CIGARS_LIFETIME_TEST = $order
        & $probe $bundle build/short.f32 "build/$order.f32" 48000 64 build/empty.txt - > "build/$order.csv" 2> "build/$order.log"
        if ($LASTEXITCODE) { throw "Probe failed for $order" }
    }
} finally {
    Remove-Item Env:WHISKY_AND_CIGARS_LIFETIME_TEST -ErrorAction SilentlyContinue
}
Get-FileHash build/sdk.f32,build/controller-first.f32
```

With 0.9.1 and 4,096 samples of the sung Ah, SDK release order produced 256 DPF controller warnings. Controller-first release produced none. The last renders were byte-identical. Private bytes at baseline, after 256 instances and after unload were 1,839,104 / 2,125,824 / 1,343,488 and 1,802,240 / 1,949,696 / 1,380,352 respectively. DPF releases the DSP at termination but retains the component wrapper while the controller reference is open. The earlier Cubase shutdown hang with 0.2.0 remains unexplained.

## Listening

With local [phrases](research/PHRASE_MOTION.md) and [Rattle references](research/RATTLE.md), install SoundFile and pyloudnorm and run `python tests/listen.py $bundle $probe`. Open `build/listen/index.html` locally and reveal the randomized pairs after listening. The generator matches loudness and checks peaks at 4× oversampling. Rebuild the page with `python tests/listen_page.py`.

For nine calibration voices and three held-out EMVD phrases, use a fresh output directory and keep the assignment key with it.

```powershell
python -m pip install -r research/requirements-analysis.txt
python tests/voice_metrics.py build/limits091.json
python tests/holdout.py $bundle $probe --out build/audition
python tests/voice_metrics.py build/limits091.json --compare build/audition
```

Use `--held-only` with `holdout.py` for the three additional voices. Export timestamped notes as JSON before closing the page. In the local keys, `pitch.spots` marks estimates over 50 cents away and `lost` counts unreliable estimates separately.

Calibration uses the nine offline references alone. It estimates partial energy within ±18 Hz of harmonics up to 2.8 kHz in stable 80 ms windows. After subtracting a scaled dry voice, the test measures energy 32–95 Hz from the nearest partial. Both measurements use dry partial energy as the reference. Outliers in `voice_metrics.json` identify passages worth listening to.

## Isolated variants

This comparison needs the local reference material. It generates a temporary header in the build tree and aligns output with the dry signal.

```powershell
cmake -S tests/variants -B build/variants -A x64
cmake --build build/variants --config Release
python tests/variants/measure.py build/variants/Release/variants.exe
```

## Reporting a problem

Use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md). Reproduce the problem in a project copy and add a repeatable regression test when possible.
