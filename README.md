# Rasp VST3

Rasp ist ein Mono-Insert für Gesang. Ein Regler reicht vom trockenen Original über körnige Rauigkeit bis zum kräftigen Growl mit hörbarer zweiter Pulsation. Der Startwert beträgt 35 %. Die Zielplattformen sind macOS auf Apple Silicon, Windows x64 und Windows ARM64.

**[Technisches Konzept](concept.md)** · **[0.1.0 und 0.2.0 bei gleichem Pegel anhören](examples/Rasp-0.1-vs-0.2.wav)** · **[Native Builds und Tests](../../actions/workflows/build.yml)**

Version 0.2.0 korrigiert die Mittelstellung. In 0.1.0 entstand bereits bei 35 % ein regelmäßiges Stark-schwach-Muster, das als tiefere Pulsation hörbar war. Die aktualisierte Mitte variiert einzelne Anregungspulse unregelmäßig. Der obere Bereich führt in den tonhöhengekoppelten Growl. Auf einer trockenen Monospur mit 35 % beginnen, an einer gehaltenen Silbe auf 50 % erhöhen, dann das Ende der Skala separat hören. Beim Update verändert sich der Klang vorhandener Automationsfahrten. Plug-in- und Parameter-ID bleiben kompatibel.

## Aktueller Forschungsstand

Der pegelgleiche Vollklangvergleich und der Python-Renderer dokumentieren die Versuche nach Version 0.2.0. Der vierte Abschnitt des vorherigen Tiefenkorn-Vergleichs ergab die gesuchte raue Kante im isolierten Tiefenbereich. Die beiden neuen Vollklangvarianten warten auf den Hörentscheid. [Hörproben, Reproduktion und Übergabe an Codex](research/README.md)

## Zielplattformen

| Ziel | CMake-Architektur | Modul im Bundle `Rasp.vst3/Contents/` | CI-Artefakt |
| --- | --- | --- | --- |
| macOS auf Apple Silicon | `arm64` | `MacOS/Rasp` | `Rasp-macOS-arm64.zip` |
| Windows x64 | `x64` | `x86_64-win/Rasp.vst3` | `Rasp-Windows-x64.zip` |
| Windows ARM64 | `ARM64` | `arm64-win/Rasp.vst3` | `Rasp-Windows-arm64.zip` |

Jede Zeile baut denselben C++17-DSP und hat dieselbe Plug-in-ID. Unter Windows auf ARM bestimmt die Architektur der DAW, welches Bundle sie laden kann. Die macOS-Entwicklungsbuilds sind ad hoc signiert. Die Prüfergebnisse eines bestimmten Commits stehen im verlinkten Workflow. Die Versionen der Hörbeispiele sind im Beispielverzeichnis gekennzeichnet.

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

Für die nächste Klangiteration ist eine gepaarte Aufnahme besonders aussagekräftig. Dieselbe Person singt dieselbe Soul-Phrase einmal clean und einmal mit der gewünschten natürlichen Körnung. Der lautheitsangepasste Vergleich soll zeigen, an welcher Silbe die zweite Pulsation zur Stimme gehört und wo sie als eigenständige tiefere Note hervortritt.
