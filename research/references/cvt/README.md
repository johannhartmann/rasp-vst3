# Nächste Referenzrunde: melodische Stimme mit Rauigkeit

Johanns Entscheidung: Die EMVD-Growls sind zu extrem. Die gesungene Melodie
muss klar erhalten bleiben. Creaking, Distortion, Rattle und melodischer Growl
werden als getrennte Kandidaten verglichen; noch keine endgültige Reglerstruktur.

Die folgenden Nummern und Bezeichnungen stammen von den CVT-Quellseiten.
Alle acht Audios wurden vom Nutzer lokal bereitgestellt. Die Original-MP3s liegen
in diesem Ordner; sie wurden nicht vom Assistenten gehört.
„Melodischer Growl“ ist unser Auswahlkriterium, kein bestätigter Befund über
eine noch nicht gehörte Aufnahme.

| Kandidat | Quelle | Männliches Beispiel | Weibliches Beispiel |
| --- | --- | --- | --- |
| Creaking in einer Gesangsphrase | [Creaking, #240](https://cvtresearch.com/description-and-sound-of-creak-creaking/) | [CVT M 240.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+240.mp3) | [CVT F 240.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+240.mp3) |
| Distortion in Curbing | [Distortion, #219](https://cvtresearch.com/effects/distortion/) | [CVT M 219.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+219.mp3) | [CVT F 219.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+219.mp3) |
| Rattle in einer Gesangsphrase | [Rattle, #245](https://cvtresearch.com/description-and-sound-of-rattle/) | [CVT M 245.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+245.mp3) | [CVT F 245.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+245.mp3) |
| Growl in Curbing | [Growl, #255](https://cvtresearch.com/description-and-sound-of-growl/) | [CVT M 255.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+255.mp3) | [CVT F 255.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+255.mp3) |

Öffentlich zugängliche Hörbeispiele sind keine CC0-Freigabe. Die Originale und
Hörkopien bleiben außerhalb der Versionsverwaltung.
Herkunft: Complete Vocal Institute / CVT Research.

## Vorbereiteter Hörvergleich

[Akustische Analyse und nächste DSP-Versuche](ANALYSIS.md) ·
[Analyseansicht](../../../build/cvt-analysis/index.html) ·
[Messwerte mit Quellenprüfsummen](analysis_metrics.json)

[Hörseite mit acht Playern](../../../build/cvt-comparison/index.html) ·
[Messwerte und Zeitmarken](../../../build/cvt-comparison/README.md) ·
[Provenienz und Prüfsummen](comparison_manifest.json)

Alle acht vollständigen Aufnahmen sind mit konstantem Gain auf −23 LUFS
angeglichen: 44,1 kHz, Stereo, PCM24. Keine Schnitte, Kompression oder
Tonhöhenänderung. Zwei Durchläufe enthalten jeweils die männlichen bzw.
weiblichen Beispiele in der Reihenfolge A Creaking, B Distortion, C Rattle,
D Growl; vier weitere Dateien vergleichen jeweils M und F einer Technik.
Zwischen Beispielen liegen 0,8 Sekunden Stille.

Die Exporte wurden erneut eingelesen: Lautheit, Samplezahl, Format,
Quantisierung und Abschnittsidentität geprüft; Originalprüfsummen unverändert.
Das weibliche Rattle-MP3 hat beim Float-Dekodieren Spitzen knapp über 0 dBFS;
die Hörkopie hat ausreichend Headroom. Daraus allein folgt kein Clippingbefund.
Gleiche integrierte Lautheit garantiert keine gleich lauten einzelnen Silben.

Reproduktion vom Projektstamm mit den Paketen aus
`research/requirements-analysis.txt`: `python research/prepare_cvt.py`.

## Hörentscheid

1. Aufnahme, Dauer, Format, Pegel und nutzbare Gesangspassagen prüfen. Einleitungen
   oder gesprochene Erklärungen nicht als Gesangsreferenz einordnen.
2. Vollständige kurze Phrasen erhalten; keinen pauschalen Mittelausschnitt
   verwenden, wenn dadurch Melodieverlauf oder Effekteinsatz verlorengehen.
3. Separate Hörkopien mit konstantem Gain angleichen, ohne Kompression,
   Tonhöhenkorrektur oder Entrauschen. Originale unverändert behalten.
4. Pro Beispiel beurteilen: Bleibt die Melodie klar? Gehört die Rauigkeit zum
   Ton? Passt ihre Stärke? Ist ein rauer Akzent oder ein durchgehend rauer Ton
   gewünscht? Welche Klangkategorie entspricht unserem Rasp-Ziel?
5. Unterschiedliche Phrasen und mögliche unterschiedliche Personen nicht als
   kontrollierte Vorher-/Nachher-Paare behandeln. Spektren unterstützen den
   Hörvergleich, beweisen aber keine physiologische Entstehung.

Eine Audio-Hörfähigkeit des Assistenten war in der bisherigen Sitzung nicht
verfügbar. Solange das so bleibt, stammen Hörurteile vom Nutzer; die lokale
Analyse liefert Messwerte, Zeitmarken und vergleichbar gepegelte Dateien.
