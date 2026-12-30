# Gesungene Rauigkeit: recherchierte Referenzen

Stand: 30.12.2026. Quelltexte und Dateimetadaten geprüft. EMVD wurde inzwischen
vom Nutzer bereitgestellt und vollständig entpackt; acht Takes sind vermessen
und als Hörvergleich aufbereitet. [Befund](EMVD_ANALYSIS.md).
Die acht ausgewählten CVT-Audios sind lokal vorhanden und als
[pegelangepasster Vergleich](cvt/README.md) vorbereitet. Es liegt kein eigenes Hörurteil
des Assistenten vor; Audioeingabe war in dieser Sitzung nicht verfügbar.

## Offenes Klangziel

Johann möchte ausschließlich menschlichen Gesang prüfen und erst nach der
Referenzauswahl am DSP weiterarbeiten. Rasp und Growl sollen unabhängig
dosierbar sein. Creaking, Distortion, Rattle und weitere gesungene Effekte
bleiben als zusätzliche Möglichkeiten offen. Noch keine endgültige Zahl
oder Anordnung von Reglern festlegen.

„Rasp“ ist vorerst unser Höreindruck, keine festgelegte physiologische
Kategorie. Die Bezeichnungen verschiedener Quellen nicht ungeprüft
gleichsetzen. Insbesondere CVT-Growl und EMVD-Death-Growl getrennt beurteilen.

## Priorität 1: Complete Vocal Institute / CVT Research

Die [Forschungsseite ist kostenlos zugänglich](https://cvtresearch.com/why-free-of-charge/).
Das Institut beschreibt Aufnahmen mit geschulten Sängerinnen und Sängern,
einschließlich verschiedener Techniken und Übergänge. Auf den folgenden
Seiten sind die nummerierten Beispiele jeweils als Female und Male verlinkt.

| Klangkategorie | Konkrete Beispiele auf der Quellseite | Zweck unserer Hörsichtung |
| --- | --- | --- |
| [Creak / Creaking](https://cvtresearch.com/description-and-sound-of-creak-creaking/) | #235 Creaking; #240 Creaking in a song; #234 Creaks in a song | Leichte Körnung während des Singens gegenüber kurzen rauen Einsätzen und Abschlüssen prüfen. Kandidaten für das bisherige Rasp-Ziel. |
| [Distortion](https://cvtresearch.com/effects/distortion/) | #219 in Curbing; #220 in Overdrive; #218 in Neutral without air | Rauigkeit mit erhaltener gesungener Note bei unterschiedlichen Ausdrucksweisen vergleichen. Gemeint ist eine Stimmtechnik, kein Verzerrer-Plug-in. |
| [Rattle](https://cvtresearch.com/description-and-sound-of-rattle/) | #241 Arytenoid rattle; #245 Adding rattle in a song | Erst die isolierte Technik, dann ihren Einsatz in einer Gesangsphrase vergleichen. |
| [Growl](https://cvtresearch.com/description-and-sound-of-growl/) | #254 in Neutral without air; #255 in Curbing; #256 in Overdrive | Sanftere und stärkere gesungene Growl-Ausprägungen vergleichen. |

Für eine erste Sichtung: jeweils Male und Female von #235, #240, #219,
#245, #254 und #255. Das ergibt zwölf benannte Beispiele und deckt vier
Klangkategorien ab. Welche davon unserem Ziel entsprechen, bleibt Hörentscheid.

Die Seiten tragen einen Copyrightvermerk des Complete Vocal Institute.
Eine CC0- oder allgemeine Weiterverbreitungslizenz wurde dort nicht gefunden.
Kostenloser Zugang ist keine Public-Domain-Freigabe. Für originale Forschungsdaten
verweist das Institut auf Kontaktaufnahme; es wurde keine Nachricht versendet.

## Priorität 2: Extreme Metal Vocals Dataset (EMVD)

[EMVD Version 1.0, Zenodo](https://zenodo.org/records/8406322), DOI
10.5281/zenodo.8406322. Die Quellseite nennt 27 Singende, Aufnahmen ohne
Instrumentalbegleitung und ohne nachträgliche Effekte sowie die Lizenz
**CC BY 4.0**. Die Kategorien enthalten Clear Voice und Death Growl.
Zusätzlich zu gehaltenen Vokalen enthält die Sammlung Gesangsphrasen.

Als Ergänzung für extremen Growl geeignet; daraus keine Gleichsetzung mit
Soul-Rasp oder CVT-Growl ableiten. Die [Publikation](https://arxiv.org/abs/2406.17732)
grenzt die Sammlung ausdrücklich von leichteren Distortion-Techniken ab.

Die [Dateimetadaten](https://zenodo.org/records/8406322/files/metadata_files.csv?download=1)
sind lokal als [emvd_metadata_files.csv](emvd_metadata_files.csv) gespeichert.
Sie enthalten 1.068 Zeilen, davon 748 mit Autorenbewertung 2. Die allgemeine
Beschreibung nennt 760 Ausschnitte; diese Angaben deshalb nicht als identische
Zählung darstellen. Von den lokal gelisteten Death-Growl-Dateien haben 164
die höchste Autorenbewertung 2. Eine solche Bewertung ersetzt kein eigenes Hören.

Erste konkrete Paare aus den Metadaten; beide Dateien eines Paars haben
Autorenbewertung 2 und stimmen in Sänger-ID, Registerkategorie und Vokal überein:

| Sänger / Register | Clean-Datei | Growl-Datei |
| --- | --- | --- |
| 2 / Low | Singer2_ClearVoice_Low_a.wav | Singer2_DeathGrowl_Low_a.wav |
| 2 / Mid | Singer2_ClearVoice_Mid_a.wav | Singer2_DeathGrowl_Mid_a.wav |
| 3 / Low | Singer3_ClearVoice_Low_a.wav | Singer3_DeathGrowl_Low_a.wav |
| 3 / Mid | Singer3_ClearVoice_Mid_a.wav | Singer3_DeathGrowl_Mid_a.wav |

Diese Paare sind etwa fünf Sekunden lang. Gleiche Registerkategorie garantiert
weder gleiche Grundfrequenz noch zeitliche Ausrichtung. Beides später messen.
Das Audioarchiv wurde vom Nutzer bereitgestellt. Auf Zenodo ist auch
[Version 1.1](https://zenodo.org/records/17813678) gelistet; obige Dateiauswahl
ist bewusst an die tatsächlich abgerufenen Metadaten von Version 1.0 gebunden.

## Zugang und nächste Abnahme

Die Fundstellen ermöglichen die gezielte Auswahl echter gesungener Effekte.
EMVD und die acht ausgewählten CVT-Aufnahmen sind vom Nutzer lokal bereitgestellt.
Die vorhandenen drei CC0-Clean-Kandidaten bleiben separat.

Nach Bereitstellung je Beispiel hörbare Technik, brauchbare Zeitfenster,
Tonhöhenerhalt, Raum/Codec/Clipping und Eignung als Referenz dokumentieren.
Dann kurze Abschnitte im Pegel angleichen und gemeinsam die Klangziele wählen.
Bis dahin keine neue DSP-Variante aus einer bloßen Quellenbezeichnung ableiten.
