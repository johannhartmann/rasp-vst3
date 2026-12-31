# Rasp VST3

Rasp adds grain and a lower rolling texture to a dry, monophonic vocal. Look for **Rasp** by **Rasp Audio** in your host. The faceplate reads **Throat Riot**.

![Throat Riot controls](plugin/rasp.jpeg)

## Windows

Cubase 16 lists Rasp under **Distortion → Mono → Rasp**.

<!-- package-info -->
Local development packages are unsigned. The x64 build runs on Intel and AMD. The combined package also contains ARM64 and Arm64EC modules for testing on Windows 11 Arm.
<!-- /package-info -->

Extract the ZIP. With the host closed, copy the **entire** `Rasp.vst3` folder to `%LOCALAPPDATA%\Programs\Common\VST3\` or install system-wide under `C:\Program Files\Common Files\VST3\`. Keep one copy in the search paths. Restart or rescan in Cubase and add Rasp as an insert on a mono audio track.

For updates, close all hosts and back up the old bundle outside the search paths. From the extracted ZIP, run `./scripts/install.ps1 -Bundle ./Rasp.vst3`. Add `-Update` to back up the old version under `%LOCALAPPDATA%\Rasp\Backups`. To uninstall, close the host and move the bundle out of the scan path. To roll back, restore the previous bundle and open a backup of your original project.

See WINDOWS.md for hardware results. Start with at least 128 samples at 48 kHz on the test PC. In a previous 128-sample run the plug-in met its deadline but one host callback ran late. Two 64-sample runs gave different results. Native Windows Arm and macOS release testing is still pending.

## Controls

| Control | Default | Effect |
|---|---:|---|
| Rasp | 35% | Irregular grain on the vowel |
| Growl | 0% | A lower roll inside the sung note |
| Auto | 0% | Favors Growl early and Rasp later, within the selected amounts |
| Creaking | 0% | Short accents on attacks, pitch changes and releases |
| Rattle | 0% | Groups of pulses on sustained vowels |
| Rattle Character | Melodic | Striking emphasizes the pulses (formerly Bold) |

Drag vertically and hold Shift for fine adjustment. Double-click to reset. With keyboard focus, press Tab to move, use the arrows or type a percentage and press Enter. Some hosts reserve keyboard shortcuts. Drag the bottom-right handle to resize the editor at a fixed 16∶9 ratio.

IN shows the mono input. The outer arcs show active modulation. Watch output levels in the host when combining strong settings. Set all four textures to zero for the latency-aligned dry signal, or use host bypass.

Browse presets with the arrows. SAVE creates a numbered file in `%APPDATA%\Rasp\Presets` or `~/Library/Application Support/Rasp/Presets`. Projects store parameter values independently of these files.

**Legacy projects** reopen in Rasp 0.2 mode, which blends Rasp into Growl above 65%. Stop playback and save a copy before switching. Switching changes the response to automation and resets the additional controls.

## Build from source

Use Git, C++17 and CMake 3.25 or newer. Windows requires Visual Studio with Desktop C++ and the matching SDK. CMake fetches pinned DPF and Pugl sources. Windows packaging and PE tests also need `python -m pip install pefile==2024.8.26`.

```powershell
cmake -S . -B build/win -G "Visual Studio 17 2022" -A x64
cmake --build build/win --config Release --target Rasp-vst3 rasp-modern rasp-dsp-check
ctest --test-dir build/win -C Release --output-on-failure
./scripts/install.ps1
```

The Windows bundle is `build/win/bin/Rasp.vst3`. Use separate build directories with `-A ARM64` and `-A ARM64EC`. The PE check examines hybrid metadata. For macOS, install Xcode and Ninja.

```sh
cmake -S . -B build/mac -G Ninja -DCMAKE_BUILD_TYPE=Release '-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64' -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
cmake --build build/mac --target Rasp-vst3 rasp-modern rasp-dsp-check
ctest --test-dir build/mac --output-on-failure
lipo build/mac/bin/Rasp.vst3/Contents/MacOS/Rasp -archs
```

## Verification and release

See the [contributor guide](CONTRIBUTING.md), [release process](RELEASE.md), [Windows test history](WINDOWS.md), [CI workflow](.github/workflows/build.yml), [implementation plan](concept.md), [research](research/PHRASE_MOTION.md) and [changelog](CHANGELOG.md).

## License

The project code and [artwork](plugin/rasp.jpeg) are [MIT licensed](LICENSE), copyright (c) Johann Hartmann. [DPF, travesty, DGL, Pugl, NanoVG and fonts](plugin/NOTICES.txt) retain their own licenses. The Steinberg SDK host is for testing only. See the terms for [examples](examples/README.md) and [reference recordings](research/references/README.md). Never ship CVT, EMVD, user recordings or derived listening files in a binary package.
