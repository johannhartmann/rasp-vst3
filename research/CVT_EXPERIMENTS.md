# CVT-informierte Offline-Versuchsreihe

[Hörseite mit A/B-Umschaltung](../build/cvt-experiments/index.html) ·
[Parameter, Herkunft, Prüfsummen und Messungen](../build/cvt-experiments/manifest.json) ·
[Messwerttabelle](../build/cvt-experiments/measurements.csv)

Die vorgeschlagene Versuchsreihe ist implementiert: **36 Einstellungen auf vier
menschlichen Ausgangstakes**, zusätzlich zwei historische Ah-Vergleiche.
Das ergibt 146 einzelne Hördateien und vier Einstiegsmontagen. Keine synthetische
Stimme, kein Sprachbeispiel und kein extern abgerufenes Audio wurde dafür benutzt.
Die Kontrolloszillatoren steuern ausschließlich vorhandenes Gesangsmaterial.

Der Echtzeit-DSP und die VST3-Parameter wurden nicht geändert. Diese Versuche
dienen dem Hörentscheid vor der Portierung. Das [Hörprotokoll des Assistenten](CVT_HOERPROTOKOLL.md)
bewertet die 146 Einzeldateien und die vier Montagen. Die Bezeichnungen der
Modelle sind Arbeitshypothesen zu den jeweiligen CVT-Stimmtechniken.

## Einstieg

Auf der Hörseite zuerst das bekannte Ah wählen und anschließend dieselben
Varianten auf den Phrasen vergleichen. Die Einstiegsmontage enthält jeweils
den vollständigen Take in dieser Reihenfolge, mit 0,65 s Pause:

1. Original.
2. Rasp 2 dB, Bewegung 15–50 Hz, H1–H3 geschützt.
3. Rasp 4 dB mit leichter Bewegung auch tiefer Teiltonpegel, 15–50 Hz.
4. Growl, eigene Rate 85 Hz, Tiefe 0,15.
5. Creaking-Akzente, Tiefe 0,16.
6. Rattle-Gruppen, Tiefe 0,24.
7. Rasp aus Variante 2 plus Growl aus Variante 4.

Die A/B-Auswahl bietet alle Einstellungen. Die Umschalttasten übernehmen die
Wiedergabeposition. Verdeckte Paarungen werden aus einer kleinen Vorauswahl
gebildet; die Zuordnung lässt sich aufdecken. Bewertungen können lokal im Browser
gespeichert und als JSON exportiert werden. Die voreingestellten Bewertungszahlen
sind neutrale Eingabevorgaben, keine Ergebnisse eines Hörtests. Es wurde keine
Bewertung für den Nutzer eingetragen.

Vier Kriterien getrennt beurteilen: Melodieerhalt, Zusammengehörigkeit der
Rauigkeit mit der Stimme, Konsonantenverständlichkeit und Stärke der Rauigkeit.
Die stärkste Fassung muss nicht die geeignetste sein. Die natürlichen CVT-Takes
sind als separate Referenzplayer eingebunden, ohne sie in die Render einzumischen.

## Material

| Take | Herkunft | Verwendung |
| --- | --- | --- |
| Bekanntes Ah | `examples/input/ahh.wav`, hy96, CC0 | Gehaltener Projektvokal; Anschluss an bisherige Hörentscheidungen. |
| EMVD 2 / Low / lyrics | `Singer2_ClearVoice_Low_lyrics.wav`, EMVD 1.0, Autorenrang 2, CC BY 4.0 | Tiefe menschliche Gesangsphrase mit Konsonanten. |
| EMVD 3 / High / lyrics | `Singer3_ClearVoice_High_lyrics.wav`, EMVD 1.0, Autorenrang 2, CC BY 4.0 | Höheres Register und wechselnder Tonhöhenverlauf. |
| Weibliche Gesangsphrase | `clean_female_soft_melody.mp3`, buggly, CC0 | Weiche Stimme; laut Quelle gesungene freie Silben, Handyaufnahme. |

Dateien vollständig, mono, 48 kHz. Keine Transposition, keine ergänzten Noten
und keine Änderungen der Phrasenlänge. Die Einordnung als Clean-Gesang folgt
den Quellenmetadaten. Die tiefe EMVD-Phrase klingt bereits rau und teils sprechnah.
Raum und Aufnahmebearbeitung
der Handyaufnahme begrenzen den Vergleich mit Studiomaterial. Vollständige
Herkunftsnachweise stehen in [references/README.md](references/README.md),
[references/EMVD_ANALYSIS.md](references/EMVD_ANALYSIS.md) und
[../examples/README.md](../examples/README.md).

Nur beim Ah kommen zwei historische Referenzen hinzu: der zweite vollständige
Take aus `Rasp-Ah-Tiefenkorn.wav` und der vierte Ah-Take (VST3 0.2.0 bei 100 %)
aus `Rasp-0.1-vs-0.2.wav`. Beide Ausschnitte werden anhand der dokumentierten
Samplelänge und Pause entnommen. Der nachfolgende gesprochene Teil der alten
Vergleichsdatei wird nicht verwendet. Diese Referenzen enthalten frühere
Bearbeitungen und sind keine isolierten Ein-Parameter-Varianten des neuen Modells.

## Versuchsmatrix

| Gruppe | Einstellungen |
| --- | --- |
| Original | Unveränderter Eingang; erst die Hörkopie bekommt konstanten Gain. |
| Rasp | 1 / 2 / 4 dB vor Energieausgleich; Bewegungsbänder 15–50 / 15–90 Hz; H4–H9 verändert, H1–H3 geschützt oder zusätzlich kleine tiefe Körnung. 12 Varianten. |
| Rasp für weiche Stimmen | 2 / 4 dB, beide Bewegungsbänder; auch tiefe Teiltonpegel dürfen sich leicht bewegen. 4 Varianten. |
| Growl | Rate f₀/3, 60 Hz, 85 Hz, nachgeführt 50–110 Hz oder weich gekoppelt; Tiefe jeweils 0,15 / 0,30. 10 Varianten. |
| Creaking | Zwei-Zyklen-Kontrast auf automatisch gewählten Akzenten; Tiefe 0,08 / 0,16. |
| Rattle | Unregelmäßige Modulationsgruppen; Tiefe 0,12 / 0,24. |
| Kombination | Rasp 2 dB / 15–50 Hz, H1–H3 geschützt, plus Growl 85 Hz bei 0,15 / 0,30. |
| Einsatz | Dieselbe schwache Kombination mit Aufbau/Ausklang 15/100, 30/40 und 30/100 ms; 15/40 ms ist die Grundvariante. |

Rasp und Growl sind im Forschungsmodell getrennte Parameter. Die Kombination
ist die Summe ihrer Differenzen zum Original, kein Überblenden von einem Modell
ins andere. Die getrennte Dosierbarkeit ist numerisch geprüft. Das ist noch
keine Änderung der in einer DAW sichtbaren Regler.

## Signalverarbeitung

Die Analyse arbeitet auf einer 24-kHz-Kopie. Das Original läuft in 48 kHz durch;
nur die Differenz wird hochgerechnet und addiert. Nullstellung bleibt vor dem
Lautheitsabgleich sampleidentisch. Die Berechnung verwendet Vor- und Nachlauf
aus der Datei und ist absichtlich noch nicht kausal.

Die Tonhöhenschätzung verwendet normalisierte Autokorrelation mit mehreren
Kandidaten, 64-ms-Fenstern, 8-ms-Schritt und einer Kontinuitätsbewertung. Sie
wird ausschließlich am unbehandelten Eingang ausgeführt. Eine Füllung über
unzuverlässige Stellen hält nur die Analysephase kontinuierlich; dort wird der
Effekt zurückgenommen. Die frühere feste Begrenzung auf 130–200 Hz entfällt.
Oktavfehler sind weiterhin möglich. Der Tracker ist kein physiologischer Sensor.

Für Rasp werden komplexe Teiltonhüllkurven aus dem Eingang demoduliert. Ihre
ursprüngliche komplexe Phase wird bei der Addition der Differenz beibehalten;
es gibt keinen zusätzlichen zufälligen Pulszeitversatz. Bewegungen der relativen
Teiltonenergie steuern komplementäre Gruppen in H4–H9. Ein momentaner
Energieausgleich hält die Gesamtenergie dieser Gruppe konstant. Bei zugeschalteter
tiefer Körnung gilt ein kleiner zusätzlicher Kontrast von 0,8 dB in H1–H3 vor
deren eigenem Energieausgleich. Das ist eine neue, vorsichtige Variante und keine
exakte Wiederholung des früher bevorzugten Ah-Renders; dieser ist separat vorhanden.

Bei der sehr weichen Stimme hat H4–H9 wenig Energie. Ein bloßes Umverteilen kann
dort kaum hörbare Rauigkeit erzeugen. Die Zusatzvariante verändert deshalb
H1–H9 mit reduzierter Gewichtung der tiefen Teiltöne (H1: Faktor 0,30) und gleicht
nur langsam über 80 ms aus. Dadurch ist auch eine leichte gemeinsame
Amplitudenbewegung möglich. Diese Variante schützt die Phase des Grundtons,
aber ausdrücklich nicht seinen unveränderten Pegel.

Die Hüllkurvenbandbreiten richten sich nach dem unteren Tonhöhenbereich der
jeweiligen Aufnahme: etwa 0,28·f₀ für die Teiltonbank und 0,44·f₀ für die
Steuerbewegung, mit Grenzen. Deshalb enthalten tiefe, ruhige Stimmen im
15–90-Hz-Versuch nicht zwangsläufig viel zusätzliche Bewegung oberhalb von 50 Hz.
Eine geringe Differenz zwischen diesen Varianten ist ein möglicher Befund,
kein Grund, künstliches Rauschen hinzuzumischen.

Growl, Creaking und Rattle modulieren ein LPC-Residuum, das anschließend durch
die geschätzte Formanthülle resynthetisiert wird. LPC-Ordnung 18, stabilisierte
Koeffizienten, 32-ms-Fenster und 8-ms-Schritt; überlappende Differenzsegmente
werden mit Hann-Gewichten addiert. Es wird kein eigener tiefer Audio-Pulszug
beigemischt. Ein Filter-Rundlauf prüft, dass Analyse und Synthese ohne Modulation
das jeweilige Segment reproduzieren.

Die nachgeführte Growl-Rate ist eine geglättete, auf 50–110 Hz begrenzte Variante
von f₀/4. Die weich gekoppelte Variante zieht diese Rate schwach zu nahegelegenen
ganzzahligen Verhältnissen, mit kontinuierlichen Gewichten und weiterer Glättung.
Das sind akustische Versuchsmodelle, keine Schätzung einer tatsächlichen
supraglottischen Eigenfrequenz.

Creaking-Akzente werden an geeigneten Pegelspitzen des stimmhaften Eingangs
angesetzt. Sie sind keine manuell markierten sprachlichen Betonungen. Rattle
verwendet reproduzierbare Gruppen von etwa 45–130 ms, variable Tiefe und eine
geglättete Rate zwischen ungefähr 55 und 95 Hz. Der Zufallsprozess steuert
Parameter, er erzeugt kein hinzugefügtes Audiorauschen.

Die Stimmhaftigkeitsfreigabe besitzt die untersuchten Aufbau-/Ausklangzeiten.
Bei unsicherem oder unvoiced Eingang greift zusätzlich eine schnellere
Rücknahme. Diese hat Vorrang vor den längeren künstlerischen Release-Werten.
Konsonantenverständlichkeit muss trotzdem gehört werden.

## Prüfung und Grenzen

Der abgeschlossene Durchlauf enthält 146 Einzeldateien und vier Montagen.
Der höchste gemessene True Peak liegt bei −1,82 dBTP. Die maximale Abweichung
des LPC-Rundlaufs beträgt etwa 1,4·10⁻¹⁶; alle geschätzten Filterpole liegen
innerhalb des Einheitskreises. Bei allen fünf Growl-Ratenmodellen mit Tiefe
0,15 stimmt der Tracker auf allen vier Takes in sämtlichen als zuverlässig
gewerteten Eingangsfenstern innerhalb von 50 Cent überein. Das begründet die
schwache Tiefe in der Einstiegsrunde, ersetzt aber keinen Hörtest.
[Gespeicherte Prüfergebnisse](cvt_experiment_checks.json).

Der Renderer prüft digitale Stille für alle 36 Einstellungen, identischen
Dry-Durchgang, lineare unabhängige Growl-Dosierung, additive Kombination,
stabile LPC-Pole, Filter-Rundlauf, endliche Samples, gleiche Länge und tatsächlich
vorhandene Signaländerung auf menschlichem Gesang. Er liest jeden PCM24-Export
erneut ein und prüft Quantisierung, −23 LUFS (Toleranz 0,03 LU), mindestens
1 dB geschätzte True-Peak-Reserve bei vierfacher Überabtastung sowie unveränderte
Quellenprüfsummen. Kein Limiter oder Kompressor wird zum Pegelabgleich verwendet.

Der Ausgang wird zusätzlich unabhängig vom Eingang mit demselben Tracker
analysiert. Gemessen wird die Übereinstimmung innerhalb von 50 Cent auf den
zuverlässigen Eingangsfenstern, einschließlich einer getrennten Angabe der
Ausgangsabdeckung. Das ist ein Warninstrument, keine Bestätigung der gehörten
Melodie. Besonders stärkere Growl-Einstellungen können den Tracker auf eine
langsamere Wiederholung ziehen. Sie bleiben als gekennzeichnete Grenzvergleiche
in der vollständigen Matrix; die Einstiegsrunde verwendet Growl-Tiefe 0,15.

Die HTML-Datei bleibt vollständig lokal und benötigt keinen Webdienst. Eine
visuelle Browserabnahme wurde durch die Browser-Sicherheitsrichtlinie für
`file:`-URLs blockiert. JavaScript-Syntax, Verknüpfungen und Mediendateien werden
direkt geprüft. Native CTest-/VST3-Hosttests wurden für diese reine Python-
Versuchsreihe nicht als bestanden behauptet: Der Plug-in-Code ist unverändert,
es gibt hier keinen vorhandenen nativen Build; CMake und ein C++-Compiler waren
nicht im Suchpfad verfügbar. Vor einer späteren Portierung gelten weiterhin
die Prüfungen aus `AGENTS.md`.

## Reproduktion

Vom Projektstamm mit den vorhandenen lokalen Quelldateien und den Paketen aus
`research/requirements-analysis.txt`:

```powershell
.venv-research\Scripts\python.exe research\render_cvt_experiments.py
```

[cvt_experiments.py](cvt_experiments.py) enthält den Forschungs-DSP,
[render_cvt_experiments.py](render_cvt_experiments.py) die Versuchsmatrix,
Exporte, Prüfungen und Hörseite. Quellen und abgeleitete Audiodateien werden
nicht in Git aufgenommen. Versionen, Parameter und Code-Prüfsummen stehen im
Manifest. Den bevorzugten Klang erst nach dem menschlichen Hörentscheid in
den Echtzeitpfad übernehmen; Phase, Konsonantenfreigabe, Puffergrenzen und
gemeldete Latenz müssen dafür gesondert umgesetzt und geprüft werden.
