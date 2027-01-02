# Whisky and Cigars VST3

<!-- web -->
[![Build and verify Whisky and Cigars](https://github.com/johannhartmann/whisky-and-cigars/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/johannhartmann/whisky-and-cigars/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-346650)](LICENSE)

[Installation](#windows) · [Controls](#controls) · [Build](#build-from-source) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)
<!-- /web -->

Whisky and Cigars is a mono vocal effect for adding a smoky edge, a low growl or a few rough accents to a sung phrase. Look for **Whisky and Cigars** by **Whisky and Cigars Audio** in your host.

<!-- web -->
![Whisky and Cigars editor with the 40-a-Day Smoker preset, 35% Rasp and Melodic character](docs/screenshots/default.png)

## First take

1. Insert Whisky and Cigars on a **mono vocal track** before reverb and delay. Start with the default 35% Rasp.
2. Hold a vowel. Turn Rasp down and raise Growl until you hear a second pulse under the note.
3. Add Creaking for the starts and ends of notes. Try Rattle on longer vowels and switch between Melodic and Striking.

Whisky and Cigars reports 96 samples of latency at 48 kHz (2 ms). Compare at matched loudness with host bypass.

## Downloads

Use [Releases](https://github.com/johannhartmann/whisky-and-cigars/releases) for signed packages when available. Until then, [build locally](#build-from-source). [Prepare release](https://github.com/johannhartmann/whisky-and-cigars/actions/workflows/release.yml) can also build unsigned Windows and macOS installers for testing. See the [release guide](RELEASE.md) for verification.

| Platform | VST3 package |
|---|---|
| Windows | One bundle with x64, ARM64 and Arm64EC modules |
| macOS | Universal Apple Silicon and Intel bundle |

### macOS

Move any previous `throat-riot.vst3` or `Rasp.vst3` outside the scan paths before installing. Run the signed PKG to install under `/Library/Audio/Plug-Ins/VST3/`. For a local build, copy `build/mac/bin/whisky-and-cigars.vst3` to `~/Library/Audio/Plug-Ins/VST3/` with the host closed. Keep one copy. Restart the host and rescan.
<!-- /web -->

## Windows

In Cubase, look under **Distortion → Mono → Whisky and Cigars**.

<!-- package-info -->
Local development packages are unsigned. The x64 build runs on Intel and AMD. The combined package also contains ARM64 and Arm64EC modules for testing on Windows 11 Arm.
<!-- /package-info -->

Close all audio hosts and run the Windows **Setup.exe**. It installs the combined bundle to `%LOCALAPPDATA%\Programs\Common\VST3\` for the current user. Setup moves an existing user installation to `%LOCALAPPDATA%\whisky-and-cigars\Backups\`. Move any system-wide installation outside the VST3 search paths first.

For manual installation, extract the ZIP and copy the **entire** `whisky-and-cigars.vst3` folder to the user directory above or to `C:\Program Files\Common Files\VST3\`. Keep one copy in the search paths. Restart or rescan in Cubase and add Whisky and Cigars as an insert on a mono audio track.

**Upgrading from Throat Riot or Rasp** — The VST3 class ID is unchanged. Use `-Update` below to move the previous bundle to a backup. For a manual installation, move the old bundle outside the scan paths first.

For updates, close all hosts and back up the old bundle outside the search paths. From the extracted ZIP, run `./scripts/install.ps1 -Bundle ./whisky-and-cigars.vst3`. Add `-Update` to back up the old version under `%LOCALAPPDATA%\whisky-and-cigars\Backups`. To uninstall, close the host and move the bundle out of the scan path. To roll back, restore the previous bundle and open a backup of your original project.

See [WINDOWS.md](WINDOWS.md) for hardware results. Start with at least 128 samples at 48 kHz on the test PC. In a previous 128-sample run the plug-in met its deadline but one host callback ran late. Two 64-sample runs gave different results. Native Windows Arm and macOS release testing is still pending.

## Controls

| Control | Default | Effect |
|---|---:|---|
| Rasp | 35% | Irregular grain on the vowel |
| Growl | 0% | A lower roll inside the sung note |
| Auto | 0% | Favors Growl early and Rasp later, within the selected amounts |
| Creaking | 0% | Short accents on attacks, pitch changes and releases |
| Rattle | 0% | Groups of pulses on sustained vowels |
| Rattle Character | Melodic | Striking emphasizes the pulses (formerly Bold) |

<!-- web -->
<details>
<summary>See the editor with Striking selected</summary>

![Custom settings with 75.8% Growl, 48.9% Creaking and 65.4% Rattle](docs/screenshots/controls.png)

</details>
<!-- /web -->

Drag vertically and hold Shift for fine adjustment. Double-click to reset. With keyboard focus, press Tab to move, use the arrows or type a percentage and press Enter. Some hosts reserve keyboard shortcuts. Drag the bottom-right handle to resize the editor at a fixed 16∶9 ratio.

IN shows the mono input. The outer arcs show active modulation. Watch output levels in the host when combining strong settings. Set all four textures to zero for the latency-aligned dry signal, or use host bypass.

Browse presets with the arrows. Double-click the preset name to restore the factory default. SAVE creates a numbered `.whisky-and-cigars` file in `%APPDATA%\whisky-and-cigars\Presets` or `~/Library/Application Support/whisky-and-cigars/Presets`. The editor reads `.throat-riot` and `.rasp` files from their original preset directories without changing them. Projects store parameter values independently of these files.

**Legacy projects** reopen in 0.2 compatibility mode, which blends Rasp into Growl above 65%. Stop playback and save a copy before switching. Switching changes the response to automation and resets the additional controls.

## Factory presets

The first six of the 26 presets keep their original order. Use the arrows in the editor to explore the four groups that follow. Try **Oak & Ember** for a full vocal line, **Flint & Steel** for the front of a note and **Smoke Rings** for a held vowel.

| # | Preset | Listen for |
|---:|---|---|
| 7 | Angel's Share | A trace of grain and a soft catch on close, quiet vocals |
| 8 | Velvet Booth | A gentle low roll under a smooth verse |
| 9 | Paper Matches | Small catches at the edges of notes with almost clean sustain |
| 10 | Blue Hour | A light flutter as a vowel settles |
| 11 | Last Call | A weathered edge for a clear, intimate lead |
| 12 | Dry County | Steady, exposed Rasp with Auto off |
| 13 | Flint & Steel | Strong creaks as the singer starts a note |
| 14 | Ash on Satin | Grain that grows with the phrase |
| 15 | Red Eye Radio | A bright rasp punctuated by short strikes |
| 16 | Barrel Proof | Dense, sustained grit for a belted line |
| 17 | Cellar Door | Growl alone, useful for finding the low pulse |
| 18 | Black Coffee | A creaky attack leading into a low roll |
| 19 | Oak & Ember | A moving blend of all four textures for a lead vocal |
| 20 | Midnight Freight | Early Growl giving way to Rasp as the phrase develops |
| 21 | Gravel Road | A heavy roll with a steady rough edge |
| 22 | Neon Halo | A clear melodic pulse on long notes |
| 23 | Smoke Rings | Rounded Rattle with a softer roll underneath |
| 24 | Loose Change | Short creaks and distinct strikes without Rasp or Growl |
| 25 | Snakebite | A sharp, forward Rattle with a raspy edge |
| 26 | Closing Time | Low Growl, pronounced catches and spaced strikes |

## Build from source

For hook setup and the native test host, see the [developer guide](docs/development.md).

Use Git, C++17 and CMake 3.25 or newer. Windows requires Visual Studio with Desktop C++ and the matching SDK. CMake fetches pinned DPF and Pugl sources. Windows packaging and PE tests also need `python -m pip install pefile==2024.8.26`.

```powershell
cmake -S . -B build/win -G "Visual Studio 17 2022" -A x64
cmake --build build/win --config Release --target whisky-and-cigars-vst3 whisky-and-cigars-modern whisky-and-cigars-dsp-check whisky-and-cigars-source
ctest --test-dir build/win -C Release --output-on-failure
./scripts/install.ps1
```

The Windows bundle is `build/win/bin/whisky-and-cigars.vst3`. Use separate build directories with `-A ARM64` and `-A ARM64EC`. The PE check examines hybrid metadata. For macOS, install Xcode and Ninja.

```sh
cmake -S . -B build/mac -G Ninja -DCMAKE_BUILD_TYPE=Release '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64' -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
cmake --build build/mac --target whisky-and-cigars-vst3 whisky-and-cigars-modern whisky-and-cigars-dsp-check whisky-and-cigars-source
ctest --test-dir build/mac --output-on-failure
lipo build/mac/bin/whisky-and-cigars.vst3/Contents/MacOS/whisky-and-cigars -archs
```

## Project documentation

See the [contributor guide](CONTRIBUTING.md), [release process](RELEASE.md), [Windows test history](WINDOWS.md), [CI workflow](.github/workflows/build.yml), [implementation plan](concept.md), [research](research/README.md) and [changelog](CHANGELOG.md).

## License

The project code and [artwork](plugin/whisky-and-cigars.jpeg) are [MIT licensed](LICENSE), copyright (c) Johann Hartmann. [DPF, travesty, DGL, Pugl, NanoVG and fonts](plugin/NOTICES.txt) retain their own licenses. The Steinberg SDK host is for testing only. See the terms for [examples](examples/README.md) and [reference recordings](research/references/README.md). Never ship CVT, EMVD, user recordings or derived listening files in a binary package.
