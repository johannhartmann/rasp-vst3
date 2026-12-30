# CVT: Rauigkeit bei erkennbarer melodischer Stimme

## Konsequenz für den nächsten Versuch

Zuerst einen **Rasp-Versuch mit stabiler Trägerphase und beweglicher Obertonbalance**
und einen **separaten Growl-Versuch mit schwacher, langsamer Modulation** vorbereiten.
Die Stärke des Growls und seine Wiederholrate müssen unabhängig einstellbar sein.
Das bisherige starre Drittelmodell bleibt eine Vergleichsvariante. Die CVT-Dateien
stützen keine einzige, für alle vier Techniken passende Pulsregel.

Das ist eine akustisch begründete Versuchshypothese, noch kein Nachweis natürlicher
Wirkung. Es wurde kein DSP geändert. Die Ergebnisse beruhen auf Messungen und
visueller Prüfung der Spektren, nicht auf einem eigenen Hörurteil des Assistenten.

## Was tatsächlich untersucht wurde

Acht vom Nutzer bereitgestellte MP3s: M/F #240 Creaking, #219 Distortion,
#245 Rattle und #255 Growl. Quellenzuordnung und SHA-256 stehen im
[Vergleichsmanifest](comparison_manifest.json). Die Kategorien sind die
Beschriftungen der CVT-Bibliothek; es gibt keine manuelle Annotation der
Effekteinsätze in diesen Dateien und keine gepaarten Clean-Takes.

[Hörvergleich](../../../build/cvt-comparison/index.html) ·
[Analyseansicht und Messdaten](../../../build/cvt-analysis/index.html) ·
[Spektrogramme aller acht Dateien](../../../build/cvt-analysis/spectrograms.png)

Die Spektrogramme zeigen in allen Aufnahmen abschnittsweise gemeinsam verlaufende
Obertonlinien. Dazwischen bzw. darum liegen je nach Passage zusätzliche Linien,
breitere Energieverteilungen und langsamere Pegelbewegungen. Gerade die
Rattle-Aufnahmen enthalten auch Abschnitte, in denen ein melodisches Raster
aus dem Audiospektrum allein nicht verlässlich bestimmt werden kann.
„Die Melodie bleibt überall erhalten“ wäre daher ein zu weit gehender Befund.

## Konkrete Beobachtungen

Alle Zeiten beziehen sich auf die jeweilige Einzeldatei, auch in den ungekürzten
pegelangepassten WAVs. Frequenzen sind gerundete akustische Rasterkandidaten,
keine bestätigten gesungenen Noten oder Messungen einzelner Gewebeschwingungen.

| Beispiel und Zeitfenster | Beobachtung im lokalen Signal | Bedeutung für den Versuch |
| --- | --- | --- |
| Creaking M, 2,30–2,55 s und 6,00–6,25 s | Im ersten Fenster klares Raster um 235 Hz; im späteren Fenster mehr Zwischenstruktur und stärkere Frequenzbewegung. Der mitlaufende Rasteranteil sinkt ungefähr von 99 % auf 83 %. | Rauigkeit verändert sich innerhalb einer Darbietung. Ein dauerhafter maximaler Effekt bildet das nicht ab. Der Prozentwert ist eine spektrale Konzentration, kein Reinheits- oder Natürlichkeitswert. |
| Creaking F, 1,00–1,25 s | Linien um 160, 320, 479, 639, 797 Hz usw.; starke Wiederholung bei etwa 160 Hz. Bezogen auf ein mögliches 320-Hz-Trägerraster ist das Halbraster nahezu gleich stark (−0,5 dB). | Creaking ist nicht gleich beliebiger Pulsjitter. Eine regelmäßige komplexere Pulsform bzw. Periodenverdopplung ist ein Kandidat. Ob 160 oder 320 Hz hier die wahrgenommene Melodienote ist, muss gehört werden. |
| Distortion M, 0,60–0,85 s → 1,60–1,85 s | Hauptlinien bleiben ungefähr bei 367–374 Hz und ihren Vielfachen; später treten u. a. Linien um 185 und 554 Hz hinzu. Das halbe Zwischenraster steigt relativ zum Hauptraster von etwa −35 auf −11 dB. Mitlaufender Rasteranteil etwa 99 % → 88 %. | Zusätzliche Struktur kann zunehmen, während der melodietragende Rasterkandidat sichtbar bleibt. Dies ist ein Vergleich zweier Stellen derselben Datei, kein kontrollierter Clean-/Distortion-Versuch. |
| Distortion F, 1,50–1,75 s | Stärkere Linien um 560, 1116 und 1685 Hz bleiben vorhanden; deutlich mehr Energie liegt daneben. Mitlaufender Rasteranteil etwa 55 %. | Dasselbe Techniklabel enthält sehr unterschiedliche Verhältnisse von Linien und Zwischenenergie. Nicht aus dem männlichen Beispiel eine universelle Verzerrungstiefe ableiten. |
| Rattle M, 1,70–1,95 s → 3,10–3,35 s | Früher ein Rasterkandidat um 354 Hz; später ausgeprägte Impulsgruppen. In zwei breiten Frequenzbändern liegen Hüllkurvenmaxima etwa bei 71 und 80 Hz. In diesem späteren Fenster kein belastbarer melodischer Rasterkandidat. | Eine stark pulsierende Zusatzkomponente kann die Tonstruktur lokal dominieren. Für unser Ziel zunächst geringe Tiefe und kurze Akzente testen. |
| Rattle F, 3,00–3,25 s | Breite, unregelmäßige Struktur; Hüllkurvenmaxima um 57–60 Hz. In diesem Fenster keine sichere melodische Rasterzuordnung. Die Übersicht zeigt auch andere Abschnitte mit ausgeprägten Obertonlinien. | Rattle als eigene Option behalten; diese starke Passage ist keine automatische Vorlage für subtilen Rasp. |
| Growl M, 0,75–1,00 s | Hauptlinien um 267, 534, 800 Hz; zusätzliche Linien beispielsweise um 354, 621 und 887 Hz. Hüllkurvenmodulation etwa 86–87 Hz, lange ACF-Wiederholung etwa 89 Hz. | Vereinbar mit einer Zusatzmodulation nahe einem Drittel des Trägerrasters. Die melodische Linienfamilie und langsamere Bewegung sind gleichzeitig vorhanden. |
| Growl F, 1,80–2,05 s | Hauptlinien um 414 und 826 Hz; zusätzliche Peaks um 468 und 879 Hz sowie um die höheren Harmonischen. Hüllkurvenmaxima etwa 56 und 60 Hz. | Die beobachteten Abstände passen nicht zu einem starren Drittel von 414 Hz. Eine langsame Modulation mit eigener Rate ist ein sinnvoller Gegenversuch; das genaue Kopplungsverhältnis ist hier nicht bewiesen. |

Die großen Unterschiede zwischen M und F sind **keine nachgewiesenen
Geschlechtsunterschiede**: Stimmen, Tonhöhen, Vokale, Ausführung und Aufnahme
sind nicht kontrolliert. Ebenso bedeutet eine starke Autokorrelation nicht,
dass der Klang sauber ist: Auch ein komplexes Muster kann sich regelmäßig
wiederholen. Ihre langsamste Wiederholung ist nicht automatisch die Melodienote.

## Entstehung laut Forschung — getrennt von unseren Messungen

- **Creaking:** CVT beschreibt ein komplexes, noch regelmäßig organisiertes
  Schwingungsmuster der Stimmlippen. Die Einordnung als glottaler Effekt stammt
  aus der [CVT-Beschreibung](https://cvtresearch.com/description-and-sound-of-creak-creaking/).
  Das lässt sich mit den beobachteten Zwischenrastern vereinbaren, beweist aber
  nicht die Anatomie einer bestimmten MP3-Passage.
- **Distortion:** In den CVT-Untersuchungen schwingen zusätzlich die Taschenfalten;
  die Stimmlippenschwingung kann dabei weiterhin regelmäßig sein.
  [Laryngeale Beobachtungen](https://cvtresearch.com/laryngeal-recognition-of-distortion/).
  Das ist keine Begründung für einen gewöhnlichen Clipper auf der gesamten Stimme.
- **Rattle:** CVT unterscheidet mehrere Entstehungsorte; bei Arytenoid-Rattle
  werden unter anderem Schwingungen der Cuneiformregion bzw. ihrer Schleimhaut
  beschrieben, bei weiterhin periodischer Stimmlippenbewegung.
  [Varianten](https://cvtresearch.com/description-and-sound-of-rattle/) und
  [laryngeale Beobachtungen](https://cvtresearch.com/laryngeal-recognition-of-arytenoid-rattle/).
  Welche Variante in #245 an welcher Stelle vorliegt, ist aus dem Label nicht bestimmt.
- **Growl:** CVT beschreibt zusätzliche quasiperiodische Schwingungen im Bereich
  der aryepiglottischen Strukturen und eine veränderte Verengung oberhalb der
  Stimmlippen. [Laryngeale Beobachtungen](https://cvtresearch.com/laryngeal-recognition-of-growl/).
  Eine zweite Bewegung kann somit zusammen mit dem tongebenden Muster auftreten.

Eine ergänzende Einzelfallstudie mit Hochgeschwindigkeitsbildern, EGG und Audio
beobachtete bei Growl wechselnde Verhältnisse von 2:1 zu 3:1 und bei Rattle von
4:1 zu 7:1 während Tonhöhengleitern. Bei Growl blieb die langsamere Bewegung
ungefähr konstant, während sich die wahrgenommene Tonhöhe änderte. Das stützt
einen flexibel gekoppelten Zusatzprozess, nicht ein universelles Verhältnis.
Die Daten stammen von einem professionellen Sänger und sind keine Kalibrierung
unserer CVT-Dateien. [Traser et al. 2025, Abschnitte 3.1.3–3.1.4](https://pmc.ncbi.nlm.nih.gov/articles/PMC12344453/).

## Warum die melodische Stimme erkennbar bleiben kann

Die melodische Identität hängt nicht allein vom tiefsten Spektralpeak ab. Eine
hinreichend ausgeprägte Familie zusammengehörender Obertonlinien kann weiterhin
dem Tonhöhenverlauf folgen, während zusätzliche Modulation weitere Linien erzeugt.
Im vereinfachten akustischen Modell erzeugt eine Amplitudenmodulation mit Rate
f_m um einen vorhandenen Teilton bei k·f_c Seitenbänder bei k·f_c ± f_m.
Das erklärt passende Spektralmuster, beweist aber keine reine AM als biologischen
Mechanismus: Pulsformänderungen, Phasenmodulation, Kopplung und Resonanzen können
ähnliche Strukturen erzeugen.

Für unseren Effekt sollten daher zeitlicher Melodieverlauf, eine tragfähige
harmonische Familie, Vokalfärbung und Konsonanten erhalten bleiben. Das bloße
Vorhandensein einer Dry-Spur garantiert dies nicht: Eine addierte, korrelierte
Differenz kann vorhandene Teiltöne auch auslöschen oder maskieren. Ein
Pitchtracker-Ergebnis allein ist ebenfalls keine ausreichende Abnahme.

## Konkrete nächste Offline-Versuche

Die folgenden Werte sind bewusst **Versuchsparameter**, keine aus acht MP3s
identifizierten physiologischen Konstanten. Alle Varianten auf denselben lokal
vorhandenen menschlichen Clean-Takes und bei gleicher Lautheit vergleichen.
Zuerst einen gehaltenen Vokal, dann eine Phrase mit Tonwechseln und Konsonanten.
CVT dient als Stilreferenz, nicht als zeitlich subtrahierbare Zielaufnahme.

### 1. Rasp: vorhandene Obertonbewegung verstärken, Trägerphase stabil halten

An die bisher bevorzugte Arbeit in `research/grain.py` anschließen: Bewegung der
relativen Teiltonstärken in den Bereich H4–H9 übertragen, zeitlichen Verlauf der
melodischen Phase beibehalten. Als Kontrollvariante H1–H3 im unveränderten
Verhältnis belassen; dagegen die bereits bevorzugte kleine Umverteilung in
H1–H3 stellen. Zuerst 1, 2 und 4 dB zusätzliche Bewegung oberhalb der tiefsten
Teiltöne vergleichen. Im ersten Versuch keine zusätzliche Pulszeitverschiebung.
Das bisher verwendete Modulationsband um 15–50 Hz ist eine Ausgangsvariante;
zusätzlich bis 90 Hz erweitern, ohne gleichzeitig die Tiefe zu ändern.

Der bestehende Renderer ist auf das etwa 167-Hz-„Ah“ zugeschnitten (feste
Analysefilter und Phasenbegrenzung). Vor Phrasenversuchen muss seine Phase dem
tatsächlichen Clean-Eingang folgen; die alten Grenzen nicht unverändert auf
Frauenstimmen oder Melodiesprünge anwenden. Dass dieser Ansatz tatsächlich
Creaking oder Distortion nachbildet, bleibt eine Hörhypothese.

### 2. Growl: schwache Modulation mit unabhängiger Rate

Die Anregung zunächst nur amplitudenmodulieren und durch die vorhandene
Formanthülle führen. Den zusätzlichen eigenen Pulszug zunächst ausschalten.
Bei gleicher Modulationstiefe drei Ratenmodelle vergleichen: fest f_c/3,
eine eigene Rate um 60 bzw. 85 Hz und eine langsam nachgeführte, begrenzte
Rate zwischen 50 und 110 Hz. Erst danach weiche Kopplung an passende
ganzzahlige Verhältnisse erproben; keine harten Umschaltungen bei Tonwechseln.
Als erste Tiefen 0,15 und 0,30 testen. Tiefe, Rate und Einsatzhüllkurve getrennt
halten. Der bestehende starke Growl ist eine Referenz für die zu dominante Richtung.

### 3. Creaking und Rattle als getrennte Erweiterungen

Für Creaking einen schwachen, phasenstabilen Zwei-Zyklen-Kontrast nur auf
ausgewählten Akzenten gegen den Rasp-Versuch stellen. Die starke Halbstruktur
des weiblichen Beispiels ist ein möglicher Grenzfall; nicht zum Standard-Rasp
machen, weil die bisherigen Hörtests eine dauerhafte Unteroktave abgelehnt haben.

Für Rattle kurze Gruppen zusätzlicher Modulation mit unregelmäßiger Tiefe und
Dauer testen. Die deutlich impulsartigen Referenzstellen begründen diese
Option, verlangen aber für unser Ziel eine wesentlich geringere Tiefe. Zunächst
keinen weiteren permanenten Oszillator mit starkem eigenen Tiefton addieren.

### 4. Einsatz und Abnahme

Stimmhaftigkeit aus dem **unbearbeiteten Eingang** bestimmen. Rasp und Growl
experimentell getrennt dosieren, sodass sich die Modelle nicht durch eine
Reglerfahrt gegenseitig ersetzen. Als Startwerte für den Effektaufbau 15–30 ms,
für das Ausklingen 40–100 ms vergleichen; bei unvoiced Konsonanten schneller
zurücknehmen. Diese Zeiten sind Designwerte, nicht in CVT gemessene Einsatzzeiten.

Für jede Variante hören: Bleibt dieselbe Melodie im Vordergrund? Gehört die
Rauigkeit zum Vokal? Entsteht eine separate tiefe Stimme? Bleiben Konsonanten
verständlich? Ist der Einsatz auf der Silbe glaubwürdig? Zusätzlich relativ
zum Clean-Take beobachten: Verlauf des ursprünglichen harmonischen Rasters,
seine Energie gegenüber Seitenbändern, mögliche Auslöschungen und Wirkung bei
Tonwechseln. Keine Rangfolge der Natürlichkeit allein aus HNR, ACF oder dem
Rasteranteil bilden. Erst die bevorzugte Offline-Variante ins VST3 übertragen
und dann native DSP-/Hosttests ausführen.

## Bezug zum vorhandenen Code

In `src/RaspDSP.h` verschiebt `raspDifference()` derzeit Pulse und verändert
deren Flanken. Die früheren Hörtests meldeten bei Pulszeitverschiebungen einen
elektrischen Eindruck; das ist ein Nutzerbefund aus früheren Versuchen, kein
neues CVT-Messergebnis. `growlDifference()` kombiniert Drittelmodulation mit
einem starken separaten Pulszug (`1.15 * drive * secondary`). In `transform()`
ersetzt Growl oberhalb von 65 % schrittweise den Rasp-Zweig. Diese drei Stellen
sind die konkreten Ansatzpunkte für die späteren isolierten Versuche.

## Reproduktion und Grenzen der Messung

`python research/analyze_cvt.py` mit `research/requirements-analysis.txt`.
Keine externen Audios, kein Training, keine Synthese, keine Änderung der Originale.
Es wird der energiereichere Stereokanal ausgewertet; die Kanäle sind hier nahezu
identisch. Nur die Analyse wird auf 16 kHz umgerechnet. Die Hörkopien bleiben
44,1-kHz-Stereo.

- Übersicht: Hann-STFT, 64 ms, Schritt 4 ms; je Datei 60 dB relativ zu ihrem
  Spektralmaximum. Zero-Padding verbessert nur das Raster der Darstellung.
- Wiederholung: 80-ms-Fenster, Schritt 10 ms, Hochpass 60 Hz,
  energie-normalisierte Autokorrelation über Suchraten von 50–900 Hz.
  Pegelmaske: maximal 30 dB unter dem stärksten Fenster, mindestens −60 dBFS.
  Diese Maske erkennt weder Gesang noch einzelne Techniken.
- Detailfenster: 250 ms, Hann. Explizit festgelegte Suchbereiche für mögliche
  Trägerraster. Summierte Leistung in ±12 Hz um ganzzahlige Linien zwischen
  80 und 4000 Hz; halbe/dritte Zwischenraster ohne die ganzzahligen Linien.
  Eine 250-ms-FFT kann durch Vibrato/Gleiter stark verbreitert werden.
- Deshalb zusätzlich ein mitlaufender Rastervergleich: alle 10 ms in einem
  80-ms-Fenster neu angepasst, ±25 Hz Linienbreite, Median des Leistungsanteils.
  Die breiteren Masken erfassen auch Teile der Zwischenstruktur. Werte mit
  unterschiedlichem f_c haben unterschiedliche Maskenabdeckung und sind kein
  universeller Rauigkeitsmaßstab. Auch die manuell begrenzte Rastersuche ist
  keine unabhängige Bestätigung der Melodietonhöhe.
- Modulation: Hilbert-Hüllkurven nach Bandpass 300–1200 und 1200–4000 Hz;
  Maximum zwischen 20 und 150 Hz im Detailfenster. Maxima am Suchrand sind
  ausdrücklich markiert. Hüllkurven können auch Schwebungen vorhandener
  Teiltöne, Übergänge und Codec-Einflüsse enthalten. Angaben um 55–60 Hz
  sind Näherungen mit mehreren Hertz Auflösungsgrenze, keine exakten Raten.

Die Rohdaten enthalten auch alternative Wiederholraten. Für die stark
unregelmäßigen Rattle-Fenster wird bewusst kein melodischer Rasterkandidat
ausgegeben. MP3-Artefakte, Raum, unterschiedliche Vokale und Bewegungen innerhalb
eines Fensters begrenzen die Deutung. Jitter-/Shimmer-Zahlen, exakte Anatomie
und ein endgültiges Urteil über Melodieerhalt werden daraus nicht behauptet.
