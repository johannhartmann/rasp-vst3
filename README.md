# Rasp VST3

Rasp ist ein Mono-Insert für Gesang. Ein Regler reicht vom trockenen Original über eine leicht angeraute Stimme bis zum Growl mit hörbarer zweiter Schwingung. Im oberen Bereich regt ein zusätzlicher Impuls pro drei erkannten Stimmpulsen die geschätzten Vokalresonanzen an. Die Automationsspur heißt **Rasp**. Der Startwert beträgt 35 %.

**[Technisches Konzept und nächste Schritte](concept.md)** · **[Hörvergleich als WAV](examples/Rasp-Hoervergleich.wav)** · **[Native Builds und Tests](../../actions/workflows/build.yml)**

Im Hörvergleich erklingt zuerst ein gehaltenes „Ah“, danach „Sonnenwende“. Jede Aufnahme ist dreimal bei **0 %, 50 % und 100 %** zu hören. Die Lautheit wurde innerhalb jeder Gruppe angeglichen. Der erste Take macht die zweite Pulsation beurteilbar, der zweite den Übergang von Konsonanten zu stimmhaften Lauten. [Quellen der Aufnahmen](examples/README.md)

## Zielplattformen

| Ziel | CMake-Architektur | Modul im Bundle `Rasp.vst3/Contents/` | CI-Artefakt |
| --- | --- | --- | --- |
| macOS auf Apple Silicon | `arm64` | `MacOS/Rasp` | `Rasp-macOS-arm64.zip` |
| Windows x64 | `x64` | `x86_64-win/Rasp.vst3` | `Rasp-Windows-x64.zip` |
| Windows ARM64 | `ARM64` | `arm64-win/Rasp.vst3` | `Rasp-Windows-arm64.zip` |

Jede Zeile baut denselben C++17-DSP und hat dieselbe Plug-in-ID. Unter Windows auf ARM bestimmt die Architektur der DAW, welches Bundle sie laden kann. Die macOS-Entwicklungsbuilds sind ad hoc signiert. Die Prüfergebnisse eines bestimmten Commits stehen im verlinkten Workflow. Der Hörvergleich und die historischen Referenzwerte stammen aus Version 0.1.0.

## Lokal bauen und testen

Erforderlich sind Git, CMake ab 3.20 und ein C++17-Compiler. Beim ersten Konfigurieren lädt CMake die festgeschriebene DPF-Revision. Die folgenden Befehle im Wurzelverzeichnis des Checkouts ausführen.

### macOS auf Apple Silicon

Mit Xcode Command Line Tools und Ninja:

```sh
cmake -S . -B build-mac -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
cmake --build build-mac --parallel
ctest --test-dir build-mac --output-on-failure
codesign --verify --strict --verbose=2 build-mac/bin/Rasp.vst3
```

Zum Ausprobieren das gesamte Bundle `build-mac/bin/Rasp.vst3` nach `~/Library/Audio/Plug-Ins/VST3/` kopieren. Cubase nativ starten und Rasp auf einer trockenen Mono-Gesangsspur vor Hall und Delay einsetzen.

### Windows x64 und Windows ARM64

Mit Visual Studio 2022 oder neuer, dem Workload **Desktopentwicklung mit C++** und den MSVC-Buildtools für die jeweilige Zielarchitektur. Auf dem Zielsystem in PowerShell ausführen. Für native Windows-ARM64-Builds die ARM64-Variante des Validators und des Hosts verwenden.

```powershell
# Windows x64
cmake -S . -B build-x64 -A x64
cmake --build build-x64 --config Release --parallel
ctest --test-dir build-x64 -C Release --output-on-failure

# Windows ARM64
cmake -S . -B build-arm64 -A ARM64
cmake --build build-arm64 --config Release --parallel
ctest --test-dir build-arm64 -C Release --output-on-failure
```

Das gesamte `bin/Rasp.vst3` aus dem jeweiligen Buildverzeichnis nach `C:\Program Files\Common Files\VST3\` kopieren. Beide ZIPs enthalten einen Ordner gleichen Namens. Für einen lokalen Hörtest das zur Hostarchitektur passende Bundle installieren.

## Einstieg für Codex

- [src/RaspDSP.h](src/RaspDSP.h) enthält Periodenschätzung, inverse Filterung, Pulsmodell, Resynthese und die Berechnung der Audiolatenz.
- [src/RaspPlugin.cpp](src/RaspPlugin.cpp) verbindet den DSP mit dem Mono-Audiobus, dem Host-Parameter und dem Latenzausgleich.
- [tests/smoke.cpp](tests/smoke.cpp) prüft den DSP ohne Host. [tests/check_vst.py](tests/check_vst.py) rendert Testsignale durch das gebaute Plug-in. Der [Workflow](.github/workflows/build.yml) enthält die nativen Validator-Aufrufe.
- [concept.md](concept.md) enthält den aktuellen Signalweg, die Grenzen der festen Dreierkopplung, messbare Akzeptanzkriterien und den Arbeitsauftrag für die nächste Iteration.

Der erste Fokus ist Plattformparität am tatsächlich geladenen Plug-in. Für die klangliche Weiterentwicklung ist das Referenzmaterial entscheidend: dieselbe Person singt dieselbe Phrase einmal clean und einmal natürlich gegrowlt. Der lautheitsangepasste Vergleich soll zeigen, an welcher Silbe die zweite Pulsation zur Stimme gehört und wo sie als eigenständige tiefere Note hervortritt.
