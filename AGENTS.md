# Mit Rasp arbeiten

Lies zuerst [concept.md](concept.md) für das Klangziel, die Messwerte und die offenen Arbeiten. Die [README](README.md) enthält die nativen Build-Befehle.

- macOS ARM64, Windows x64 und Windows ARM64 sind gleichrangige Ziele. Prüfe bei Architekturänderungen den tatsächlichen Mach-O- bzw. PE-Modultyp, den VST3-Bundlepfad und das Laden in einem Host derselben Architektur.
- Für bestehende DAW-Projekte sind Plug-in-ID, Parameteridentität, Bereich von 0 bis 100 %, Startwert 35 % und Mono-Busbelegung relevant. Der Host muss die tatsächliche Latenz erfahren.
- Allokationen und Vorberechnungen gehören in `prepare`. Der Audiopfad in `run` und `process` braucht eine begrenzte Laufzeit und bleibt frei von I/O und Sperren.
- Bei DSP-Änderungen den nativen CTest und die Signaltests durch das gebaute VST3 ausführen, soweit ein passender Host verfügbar ist. Im oberen Reglerbereich sowohl die Melodietonhöhe als auch die zweite Pulsation prüfen. Ein bestandener Spektraltest belegt die Kopplung. Für Natürlichkeit zählt der pegelangepasste Hörvergleich.
