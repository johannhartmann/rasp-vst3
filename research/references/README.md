# Menschlicher Gesang als Referenz

**Erweiterte Recherche:** [SOURCES.md](SOURCES.md) enthält konkrete gesungene
Creaking-, Distortion-, Rattle- und Growl-Beispiele sowie Clean-/Death-Growl-Paare
aus Forschungsmetadaten. EMVD wurde inzwischen vom Nutzer bereitgestellt und
entpackt; [erste Messauswertung und Hörvergleich](EMVD_ANALYSIS.md).
Die acht CVT-Audios sind ebenfalls lokal bereitgestellt und als
[Vergleich bei −23 LUFS](cvt/README.md) vorbereitet. Die Effektauswahl und spätere
Reglerstruktur bleiben offen.

Arbeitsziel vom 30.12.2026: Rasp und Growl als zwei unabhängig regelbare
Eigenschaften entwickeln. Rasp soll Körnung im gesungenen Ton liefern; Growl
soll eine zusätzliche tiefere Pulsation ermöglichen. Der bestehende VST3-DSP
ist durch diese Materialsammlung noch nicht geändert.

Ausschließlich menschlichen Gesang prüfen: gesungene Vokale und Phrasen.
Keine synthetischen Stimmen, Monstergeräusche, gesprochenen Beispiele,
Stöhn- oder Knurrgeräusche als Ersatz für Gesang verwenden.

## Heruntergeladene Kandidaten

Die Einordnung beruht bisher auf den Angaben der Urheber. Die Dateien wurden
noch nicht abgehört und sind noch keine bestätigten Clean-Referenzen.
Alle drei Quellseiten weisen CC0 aus.

| Datei | Urheber / Quelle | Dauer laut Quelle | Angaben und Einschränkungen |
| --- | --- | --- | --- |
| [clean_female_dry_chops.mp3](clean_female_dry_chops.mp3) | [f-r-a-g-i-l-e: Dry Vocal Chops, Female](https://freesound.org/people/f-r-a-g-i-l-e/sounds/478626/) | 31,161 s | Eigener Gesang, geschnitten und neu zusammengesetzt; laut Beschreibung ohne Autotune, Hall oder andere Bearbeitung. Urheberin nennt leichte Erkältung. Schnittstellen nicht als natürliche Stimmübergänge analysieren. |
| [clean_female_freestyle.mp3](clean_female_freestyle.mp3) | [buggly: feminine voice singing freestyle melody](https://freesound.org/people/buggly/sounds/697384/) | 22,634 s | Freie Gesangsimprovisation, Android-Handyaufnahme. Raum, Hintergrund und Aufnahmeverarbeitung noch zu prüfen. |
| [clean_female_soft_melody.mp3](clean_female_soft_melody.mp3) | [buggly: feminine singing gibberish soft melody](https://freesound.org/people/buggly/sounds/752368/) | 13,653 s | Gesungene freie Silben, Android-Handyaufnahme; dieselbe Urheberin wie beim vorigen Beispiel. |

Das sind drei Aufnahmen von zwei Stimmen, kein ausgewogener Stimmkorpus.
Die Downloads sind öffentliche HQ-MP3-Vorschauen, keine verlustfreien Originale.
Die Originaldownloads verlangen eine Freesound-Anmeldung; die ersten Quellen
wurden bereits als M4A hochgeladen. Die Vorschauen eignen sich zunächst zur
Hörsichtung. Codec-Artefakte können Messungen feiner Rauigkeit beeinflussen;
eine WAV-Konvertierung stellt verlorene Information nicht wieder her.

[manifest.json](manifest.json) enthält Quellseiten, konkrete Download-URLs,
Lizenzlinks, Dateigrößen und SHA-256-Prüfsummen. Der Download ist mit
`python research/fetch_cc0_references.py` aus dem Projektstamm wiederholbar
(Netzwerkzugriff erforderlich).

## Noch fehlend

- Natürlich gesungener Soul-/Rock-Rasp mit erkennbarer Tonhöhe.
- Melodischer Growl, bevorzugt mit Übergang aus einer sauberen Note; EMVD liefert zunächst Death-Growl-Kandidaten.
- Breitere Hörsichtung: EMVD enthält weitere Stimmen und Register, bisher sind acht Takes vermessen.
- Möglichst dieselbe Person und Phrase clean, mit Rasp und mit Growl.

Die bisher gefundenen CC0-Growl-Treffer waren Geräusche oder Monsterimitationen
und wurden nicht heruntergeladen. Der Nutzer hat inzwischen EMVD bereitgestellt.
Die verglichenen EMVD-Death-Growls sind Johann zu extrem. Für feineren Rasp
und weitere Techniken stehen jetzt die acht CVT-Beispiele zum Hörvergleich
bereit; ihre klangliche Eignung ist noch zu beurteilen. Die Sammlung belegt
noch keine Natürlichkeit des Effekts.
