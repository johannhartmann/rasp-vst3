# Throat Riot VST3

<!-- web -->
[![Build and verify Throat Riot](https://github.com/johannhartmann/throat-riot/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/johannhartmann/throat-riot/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-346650)](LICENSE)

[Installation](#windows) · [Controls](#controls) · [Build](#build-from-source) · [Development](docs/development.md) · [Changelog](CHANGELOG.md)
<!-- /web -->

Throat Riot adds grain and a lower rolling texture to a dry, monophonic vocal. Look for **Throat Riot** by **Throat Riot Audio** in your host.

<!-- web -->
![Throat Riot editor with the 40-a-Day Smoker preset, 35% Rasp and Melodic character](docs/screenshots/default.png)

## First take

1. Insert Throat Riot on a **mono vocal track** before reverb and delay. Start with the default 35% Rasp.
2. Hold a vowel. Turn Rasp down and raise Growl until you hear a second pulse under the note.
3. Add Creaking for the starts and ends of notes. Try Rattle on longer vowels and switch between Melodic and Striking.

Throat Riot reports 96 samples of latency at 48 kHz (2 ms). Compare at matched loudness with host bypass.

## Downloads

Use [Releases](https://github.com/johannhartmann/throat-riot/releases) for signed packages when available. Until then, [build locally](#build-from-source). [Prepare release](https://github.com/johannhartmann/throat-riot/actions/workflows/release.yml) can also build unsigned Windows and macOS installers for testing. See the [release guide](RELEASE.md) for verification.

| Platform | VST3 package |
|---|---|
| Windows | One bundle with x64, ARM64 and Arm64EC modules |
| macOS | Universal Apple Silicon and Intel bundle |

### macOS

Move any previous `Rasp.vst3` outside the scan paths before installing. Run the signed PKG to install under `/Library/Audio/Plug-Ins/VST3/`. For a local build, copy `build/mac/bin/throat-riot.vst3` to `~/Library/Audio/Plug-Ins/VST3/` with the host closed. Keep one copy. Restart the host and rescan.
<!-- /web -->

## Windows

In Cubase, look under **Distortion → Mono → Throat Riot**.

<!-- package-info -->
Local development packages are unsigned. The x64 build runs on Intel and AMD. The combined package also contains ARM64 and Arm64EC modules for testing on Windows 11 Arm.
<!-- /package-info -->

Close all audio hosts and run the Windows **Setup.exe**. It installs the combined bundle to `%LOCALAPPDATA%\Programs\Common\VST3\` for the current user. Setup moves an existing user installation of Throat Riot or Rasp to `%LOCALAPPDATA%\throat-riot\Backups\`. Move any system-wide installation outside the VST3 search paths first.

For manual installation, extract the ZIP and copy the **entire** `throat-riot.vst3` folder to the user directory above or to `C:\Program Files\Common Files\VST3\`. Keep one copy in the search paths. Restart or rescan in Cubase and add Throat Riot as an insert on a mono audio track.

**Upgrading from Rasp** — The VST3 class ID is unchanged. Use `-Update` below to move the previous bundle to a backup. For a manual installation, move the old bundle outside the scan paths first.

For updates, close all hosts and back up the old bundle outside the search paths. From the extracted ZIP, run `./scripts/install.ps1 -Bundle ./throat-riot.vst3`. Add `-Update` to back up the old version under `%LOCALAPPDATA%\throat-riot\Backups`. To uninstall, close the host and move the bundle out of the scan path. To roll back, restore the previous bundle and open a backup of your original project.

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
<summary>See the compact editor with Striking selected</summary>

![Custom settings with 75.8% Growl, 48.9% Creaking and 65.4% Rattle](docs/screenshots/controls.png)

</details>
<!-- /web -->

Drag vertically and hold Shift for fine adjustment. Double-click to reset. With keyboard focus, press Tab to move, use the arrows or type a percentage and press Enter. Some hosts reserve keyboard shortcuts. Drag the bottom-right handle to resize the editor at a fixed 16∶9 ratio.

IN shows the mono input. The outer arcs show active modulation. Watch output levels in the host when combining strong settings. Set all four textures to zero for the latency-aligned dry signal, or use host bypass.

Browse presets with the arrows. SAVE creates a numbered file in `%APPDATA%\throat-riot\Presets` or `~/Library/Application Support/throat-riot/Presets`. The editor also reads .rasp files from the previous preset directory as imported presets. Projects store parameter values independently of these files.

**Legacy projects** reopen in 0.2 compatibility mode, which blends Rasp into Growl above 65%. Stop playback and save a copy before switching. Switching changes the response to automation and resets the additional controls.

## Build from source

For hook setup and the native test host, see the [developer guide](docs/development.md).

Use Git, C++17 and CMake 3.25 or newer. Windows requires Visual Studio with Desktop C++ and the matching SDK. CMake fetches pinned DPF and Pugl sources. Windows packaging and PE tests also need `python -m pip install pefile==2024.8.26`.

```powershell
cmake -S . -B build/win -G "Visual Studio 17 2022" -A x64
cmake --build build/win --config Release --target throat-riot-vst3 throat-riot-modern throat-riot-dsp-check
ctest --test-dir build/win -C Release --output-on-failure
./scripts/install.ps1
```

The Windows bundle is `build/win/bin/throat-riot.vst3`. Use separate build directories with `-A ARM64` and `-A ARM64EC`. The PE check examines hybrid metadata. For macOS, install Xcode and Ninja.

```sh
cmake -S . -B build/mac -G Ninja -DCMAKE_BUILD_TYPE=Release '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64' -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
cmake --build build/mac --target throat-riot-vst3 throat-riot-modern throat-riot-dsp-check
ctest --test-dir build/mac --output-on-failure
lipo build/mac/bin/throat-riot.vst3/Contents/MacOS/throat-riot -archs
```

## Project documentation

See the [contributor guide](CONTRIBUTING.md), [release process](RELEASE.md), [Windows test history](WINDOWS.md), [CI workflow](.github/workflows/build.yml), [implementation plan](concept.md), [research](research/README.md) and [changelog](CHANGELOG.md).

## License

The project code and [artwork](plugin/throat-riot.jpeg) are [MIT licensed](LICENSE), copyright (c) Johann Hartmann. [DPF, travesty, DGL, Pugl, NanoVG and fonts](plugin/NOTICES.txt) retain their own licenses. The Steinberg SDK host is for testing only. See the terms for [examples](examples/README.md) and [reference recordings](research/references/README.md). Never ship CVT, EMVD, user recordings or derived listening files in a binary package.
