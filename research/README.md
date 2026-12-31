# Soul-Rasp im Vollklang

**[Physikalische Offline-Versuche](physical/README.md)** mit getrenntem Rasp und Growl,
gepulstem Creaking und gruppiertem Rattle. Die Hörseite vergleicht die bisherige
und die neue Fassung auf sechs pegelangepassten Aufnahmen. Die Tests laufen
mit dem vorhandenen Ah. Eigene Gesangsspuren lassen sich direkt rendern.

[Rattle · melodisch und markant](RATTLE.md) mit einem
[direkten Vergleich](../build/phrase-motion/Rattle-AB.wav) zur bisherigen Gruppenfassung.

**Dritte Hörserie** mit [automatischen Akzenten](PHRASE_MOTION.md) auf neun
Stimmen. [Hörseite mit Verläufen und A/B-Umschaltung](../build/phrase-motion/index.html).

**Zweite Hörserie** mit [gezielten Akzenten und automatischer Steuerung](VOCAL_MOTION.md)
auf sechs Stimmen. [Direkt zum Hörvergleich](../build/vocal-motion/index.html).

**Erste Hörserie:** Die [CVT-informierten Offline-Versuche](CVT_EXPERIMENTS.md)
sind umgesetzt: 36 Einstellungen auf vier menschlichen Takes, mit getrennten
Rasp-/Growl-Parametern, Creaking, Rattle und Varianten der Einsatzhüllkurve.
[Hörseite mit A/B-Vergleich](../build/cvt-experiments/index.html).
[Hörprotokoll des Assistenten mit fünf verdeckten Vergleichen](CVT_HOERPROTOKOLL.md).
Alle Hörkopien liegen bei −23 LUFS. Der VST3-DSP bleibt bis zum Hörentscheid
unverändert; die Prüfungen bestätigen Funktion, nicht Natürlichkeit.

**Neuer Arbeitsschritt:** Rasp und Growl unabhängig regelbar entwickeln und
ausschließlich an menschlichem Gesang prüfen. Erste heruntergeladene
Gesangskandidaten, Herkunft und offene Referenzlücken stehen in
[references/README.md](references/README.md).
Auch Creaking, Distortion und Rattle bleiben als eigene Optionen offen.
[Konkrete Referenzquellen und Hörliste](references/SOURCES.md).
Weitere DSP-Arbeit folgt erst nach Auswahl geeigneter gesungener Referenzen.

**EMVD ist jetzt lokal verfügbar:** Vier Clean-/Death-Growl-Paare sind vermessen
und als 27,8-s-Hörvergleich bei −23 LUFS vorbereitet.
[Referenzbericht und Hördateien](references/EMVD_ANALYSIS.md).

**Johanns Hörurteil:** Die EMVD-Growls sind zu extrem. Die melodische Stimme
muss erhalten bleiben. Die acht vom Nutzer bereitgestellten Beispiele der
[CVT-Auswahl](references/cvt/README.md) für Creaking, Distortion, Rattle und
Growl sind vollständig auf −23 LUFS angeglichen. Die
[Hörseite](../build/cvt-comparison/index.html) ist für den nächsten Hörentscheid bereit.

**CVT-Analyse:** Alle acht Aufnahmen sind akustisch untersucht.
[Befunde, Zeitfenster und konkrete nächste Versuche](references/cvt/ANALYSIS.md):
phasenstabile Obertonbewegung für Rasp und schwache Modulation mit
eigener Rate für Growl sind jetzt als Offline-Varianten verfügbar. Das sind
Versuchshypothesen; der Echtzeit-DSP wurde dafür noch nicht geändert.

**Weiter mit dem [Vollklangvergleich](listening/Rasp-Ah-Kante-im-Vollklang.wav).** Alle drei Abschnitte spielen dasselbe vollständige „Ah“ bei 48 kHz mono und rund −16,52 LUFS. Sie sind je 2,49325 s lang. Die beiden neuen Varianten wurden vor der Übergabe gerendert. Johanns Hörurteil dazu steht aus.

| Start | Fassung | Hörfrage |
| --- | --- | --- |
| 0,00000 s | Das zweite „Ah“ aus dem vorigen Tiefenkorn-Vergleich, sampleidentisch | Referenz. In der Gesamtstimme geht die tiefe Kante noch etwas unter. |
| 2,71325 s | Stärkere Umverteilung von Energie zwischen den ersten drei Teiltönen | Trägt diese Bewegung allein schon durch den Vokal? |
| 5,42650 s | Gleiche tiefe Bewegung, zusätzlich auf die relativen Stärken der vorhandenen Teiltöne H4 bis H9 übertragen | Wird die Kante als Teil der ganzen Stimme hörbar, ohne Growl oder den früheren elektrischen Eindruck? |

## Was die Hörtests ergeben haben

| Vergleich | Ergebnis auf dieser Stimme |
| --- | --- |
| [Diagnose bei 50 %](listening/Rasp-Diagnose-Ah-50.wav) | Variante C bei 5,43 s gefiel besser, klang aber weiter wie ein defektes elektrisches Gerät. Das zufällige Verschieben einzelner Pulse erzeugte beim Zumischen Einbrüche um 3 kHz. In 97 von 459 Fenstern verlor das Band 2,5–3,5 kHz mehr als 6 dB gegenüber dem trockenen Take. Nach Entfernen des zufälligen Zeitversatzes waren es 0 von 459. |
| [Stimmtextur](listening/Rasp-Ah-Stimmtextur.wav) | Take 4 bei 8,14 s verstärkt vorhandene Abweichungen zwischen benachbarten Stimmpulsen an derselben Schwingungsphase. Das klang weniger kaputt. Der Soul-Rasp fehlte noch. |
| [Kante und Körper](listening/Rasp-Ah-Kante-und-Koerper.wav) | Take 3 bei 5,43 s klang voller. In der Tiefe war für Johann hauptsächlich Wärme hörbar. |
| [Tiefenkorn](listening/Rasp-Ah-Tiefenkorn.wav) | In Take 4 bei 8,14 s hörte Johann die gesuchte raue Kante im isolierten Tiefenbereich. Take 2 bei 2,71 s ist derselbe bearbeitete Vokal in voller Bandbreite. Hier ging die Kante noch etwas unter. |

## Offline reproduzieren

Vom Projektstamm aus ausführen. Erforderlich sind Python, NumPy, SciPy und FFmpeg mit dem Filter `loudnorm` im Suchpfad. Die Referenzumgebung nutzte Python 3.12, NumPy 2.3.5, SciPy 1.17.0 und FFmpeg 7.1.6.

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python research/render.py --out build/research --verify
```

Der Renderer startet bei [ahh.wav](../examples/input/ahh.wav), schreibt die beiden letzten Hörvergleiche und prüft sie sowie die vorangegangenen Ausgangstakes gegen die gespeicherten PCM16-Samples. Die Toleranz beträgt einen Quantisierungsschritt. Die Prüffunktion verwendet die Referenz-WAVs ausschließlich zum Vergleich. Herkunft des trockenen Vokals: „ahh.wav“, hy96, CC0. [Quellennachweis](../examples/README.md)

[body.py](body.py) bildet die Versuche bis zur vollen, warmen Stimme ab. [grain.py](grain.py) verteilt die Energie der vorhandenen tiefen Teiltöne bei laufender Phase neu. Zeitliche Änderungen im Verhältnis dieser Teiltöne steuern im letzten Versuch auch benachbarte Obertöne. Die mittlere Energie der einzelnen Teiltöne und die kurzfristige Energiesumme ihrer Gruppe dienen als Nebenbedingungen. Das hält eine allgemeine Lautstärkeschwankung klein.

## Übergabe an die VST3-Implementierung

Die Messungen beziehen sich auf einen einzelnen gehaltenen Vokal um 167 Hz. In der letzten Fassung folgte die zusätzliche Bewegung im Bereich H4 bis H8 dem tiefen Korn im Modulationsband 18–55 Hz (kreuzvalidiertes R² = 0,83). Die mittlere Leistung dieser Teiltöne änderte sich um −0,03 dB gegenüber Take 1. Die Messung belegt die Kopplung. Das Urteil über den Soul-Rasp steht aus.

Der erste Schritt ist der Hörentscheid zwischen Take 2 und 3 im Vollklangvergleich. Anschließend die bevorzugte Fassung auf einer gesungenen Phrase mit Konsonanten, wechselnden Tonhöhen und unterschiedlichen Registern prüfen. Der [C++-DSP](../src/RaspDSP.h) entspricht Version 0.2.0. Der Forschungsrenderer nutzt Filter mit Zugriff auf zukünftige Samples, feste Annahmen über diesen Vokal und einen Energieabgleich über den ganzen Take. Für die spätere Portierung sind ein kausaler Tonhöhentracker, begrenzte Vorausschau und ein gleitender Energieabgleich zu erproben. Den VST3-Render bei gleicher Lautheit gegen den ausgewählten Referenzabschnitt hören. Plattformziele und Host-Vertrag stehen im [Konzept](../concept.md).
