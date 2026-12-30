# Rasp – von leichter Rauigkeit zum hörbaren Growl

**Rasp** ist ein VST3-Insert für eine einzelne, trockene Gesangsstimme. Ein automatisierbarer Regler soll eine saubere Phrase zunächst anrauen und bei Vollanschlag eine zweite, tiefere Pulsation hörbar machen. Die gesungene Melodie, Vokale und Konsonanten sollen auch dann erkennbar bleiben. Als Klangreferenz eignet sich ein zweiter Take derselben Person, in dem sie dieselbe Phrase mit natürlichem Growl singt.

## Warum eine zweite Schwingung?

Traser et al. beobachteten beim Growl eines professionellen Sängers während eines Glissandos einen Wechsel von zwei auf drei glottale Zyklen pro supraglottischem Zyklus. Die tiefere Schwingung blieb dabei ungefähr auf derselben Frequenz, während die gesungene Tonhöhe stieg. Ein zusätzlicher Puls je drei Eingangsperioden könnte entsprechend als zweite Schwingung *in* der Stimme hörbar werden. Das feste Verhältnis im Prototyp ist eine Vereinfachung dieser Einzelfallbeobachtung. [Traser et al., 2025, Abschnitt 3.1.3](https://doi.org/10.1098/rsif.2025.0086)

Bailly et al. fanden in Aufnahmen von fünf Personen bei verschiedenen Stimmgesten periodische und aperiodische Bewegungen der Taschenfalten sowie unterschiedliche Wechselwirkungen mit der glottalen Schwingung. Loscos und Bonada zeigten bereits eine Audiotransformation, bei der Amplituden- und Phasenmuster von Subharmonischen die Rauigkeit und den Growl bestimmen. Das motiviert die Arbeit an Pulsform, Kopplung und Einsatzzeit. Die hier beschriebene Implementierung ist ein akustisches Modell. [Bailly et al., 2014](https://pubmed.ncbi.nlm.nih.gov/24687091/) · [Loscos & Bonada, DAFx 2004](https://dafx.de/paper-archive/2004/P_049.PDF)

## Signalmodell des Prototyps

Der Eingang bleibt als zeitlich angepasste Originalspur in voller Bandbreite erhalten. Parallel läuft ein Analyse- und Effektpfad bei rund 12 kHz.

1. **Periode erkennen.** Alle 6 ms schätzt eine normierte Autokorrelation mit einem 24-ms-Vergleichsfenster die Periode im Bereich von ungefähr 58 bis 720 Hz. Ein fortlaufender Vergleich mit der vorigen Periode prüft die lokale Stimmhaftigkeit. Unsichere Periodizität, geringe Energie und schnelle Pegelanstiege verringern den Effekt.
2. **Anregung freilegen.** Ein LPC-Gitterfilter der Ordnung 14 schätzt die spektrale Hülle der Stimme. Inverse Filterung liefert das Residuum als Näherung der Anregung. Starke lokale Residuumspitzen ziehen die Phase des Pulszählers zur vermuteten Schließphase.
3. **Pulse verändern.** Im unteren und mittleren Reglerbereich variiert das Gewicht benachbarter Zyklen. Kleine, von Periode zu Periode geglättete Zeit- und Pegeländerungen lockern die Alternanz auf. Im oberen Bereich kommt eine asymmetrische zweite Pulsfolge mit einem kurzen Schließimpuls und längerer Rückkehr hinzu. Ihre Stärke folgt der gemessenen Residualenergie. Sie verändert zugleich die Amplitude des ursprünglichen Pulszugs.
4. **Differenz resynthetisieren.** Der Synthesefilter prägt der Differenz zwischen veränderter und ursprünglicher Anregung die geschätzte spektrale Hülle auf. Der Effektpfad wird hochgerechnet und zur verzögerungsangepassten Originalstimme addiert. Der Zufallsprozess steuert einzelne Pulse, ein additives Rauschsignal ist dafür entbehrlich.

| Regler | Hörziel und messbares Verhalten |
|---|---|
| 0 % | Nach dem Einschwingen bitidentisch zum latenzkompensierten Original. |
| 20–50 % | Leichte bis ausgeprägte raue Kante. Die alternierende Pulsstärke kann Anteile im halben Grundfrequenzraster erzeugen. |
| 58–96 % | Die Dreierkopplung fährt kontinuierlich ein. Die zweite Pulsfolge gewinnt an Lautstärke und prägt die Zwischenharmonischen. |
| 100 % | Bei 180 Hz Eingangsgrundfrequenz soll eine Pulsation um 60 Hz mit Teiltönen etwa bei 120 und 240 Hz hörbar sein. Die gesungene Melodienote soll weiterhin bei 180 Hz wahrgenommen werden. |

**Grenzen.** Der Frequenzbereich beschreibt den Suchraum des Trackers. Oktavfehler, sehr kurze Noten, Doppelungen, Hall und bereits stark behauchte oder irreguläre Stimmen können die Schätzung stören. Die Analyse braucht aus Stille ungefähr 40–45 ms stimmhaften Verlauf. Die gemeldete Audiolatenz beträgt bei 48 kHz nur 96 Samples (2 ms). Der tiefere Anteil kann bei hohen Noten als eigene Stimme erscheinen. Ein Referenzvergleich muss gerade diesen Fehler erkennbar machen.

## Hörbefund: Die Mitte klingt bereits nach Growl

Der erste Hörvergleich hat das musikalische Ziel im unteren und mittleren Reglerbereich verfehlt. Der gewünschte Soul-Rasp soll als Korn im gesungenen Ton wahrnehmbar sein. Bei 0.1.0 tritt schon vor dem eigentlichen Growl eine tiefere, regelmäßige Pulsation hervor.

Unterhalb von 58 % ist der explizite Drittel-Oszillator ausgeblendet. In diesem Bereich schwächt der DSP alternierende Stimmpulse ab. Bei 180 Hz Eingangsfrequenz wiederholt sich das Muster also 90-mal pro Sekunde, solange der Vokal als hinreichend periodisch gilt. Das erzeugt ein Halbraster zwischen den ursprünglichen Harmonischen. Die Zufallsterme verändern seine Tiefe und die Pulszeitpunkte. Eine regelmäßige Komponente bleibt bestehen.

**Kontrollversuch auf dem importierten DSP.** Drei sonst identische Render eines synthetischen 240-Hz-Vokals, bei 48 kHz und 35 % Reglerstellung. Gemessen wurde die summierte Leistung in schmalen Frequenzbändern um die Halbrasterlinien (120, 360, 600 Hz usw.) relativ zu den ganzzahligen Harmonischen bis knapp 2,9 kHz. Analysefenster 0,5–1,5 s, Hann-Fenster, Bandbreite ±4 Hz.

| Variante | Halbraster relativ zum harmonischen Raster |
| --- | ---: |
| 0.1.0 unverändert | −18,8 dB |
| Alternierender Amplitudenterm abgeschaltet | −45,4 dB |
| Zufällige Zeit- und Tiefenschwankungen abgeschaltet | −18,4 dB |

Derselbe Eingriff am aufgenommenen „Ah“ aus dem Hörvergleich verringert bei 35 % den RMS-Abstand zum trockenen Signal um 6,3 dB (Alternanz aus) bzw. 1,1 dB (Zufall aus). Das sind zwei separate Eingriffe mit Wechselwirkungen. Die Werte messen weder wahrgenommene Natürlichkeit noch prozentuale Beiträge. Die bisherigen Spektraltests prüfen den aussteuerbaren Growl. Ein eigener Abnahmetest für Soul-Rasp im mittleren Bereich fehlte.

**Nächster Klangversuch.** Das 1:3-Modell für den oberen Anschlag erhalten. Den unteren und mittleren Bereich getrennt entwickeln. Als erste Vergleichsvarianten (a) unregelmäßige, zeitlich begrenzte Abweichungen einzelner Pulse und (b) Änderungen ihrer Schließflanke bei stabiler mittlerer Tonhöhe testen. Mit einer gehaltenen Note und einer Soul-Phrase vergleichen, ob bei vergleichbarer Rauigkeit die Melodienote im Vordergrund bleibt, die Reibung zum Vokal gehört und auf betonten Silben plausibel einsetzen kann. Ein einzelner Sänger oder eine einzelne Aufnahme belegt keinen einheitlichen physiologischen Mechanismus für Soul-Rasp.

Eine Spektralanalyse von Charley Pattons Bluesstimme unterscheidet durchgängige feine Unregelmäßigkeit von deutlich hervortretenden Subharmonischen auf einzelnen lauteren Silben. Für Soul beschreibt Heidemann bei Otis Redding raue Akzente und eine andere Färbung in leisen Passagen. Das sind Anhaltspunkte für das Design von Hörtests. [Hähnel, Abschnitt 4](https://www.hfm-weimar.de/popvoices/media/patton_charley/patton_charley.pdf) · [Heidemann, Abschnitt 3.8](https://www.mtosmt.org/issues/mto.16.22.1/mto.16.22.1.heidemann.html)

## Zielplattformen

| Ziel | Artefakt | Abnahme |
|---|---|---|
| macOS auf Apple Silicon | Natives ARM64-VST3-Bundle | Binärarchitektur und Signatur prüfen, in einem nativ laufenden Host scannen, instanziieren, rendern, entladen und erneut öffnen. |
| Windows x64 | VST3-Bundle mit x86-64-PE-Modul | Architektur prüfen, mit nativem x64-Host scannen, instanziieren, rendern, entladen und erneut öffnen. |
| Windows ARM64 | VST3-Bundle mit ARM64-PE-Modul | Architektur prüfen, mit nativem Windows-ARM64-Host scannen, instanziieren, rendern, entladen und erneut öffnen. |

Alle drei Builds verwenden denselben C++17-DSP und dieselbe VST3-Identität. Ein Mono-Eingang und ein Mono-Ausgang, ein Host-Parameter `Rasp` von 0 bis 100 %, Startwert 35 %, Host-Automation, Wiederherstellen des gespeicherten Werts, gemeldete Latenz und ein generischer Hosteditor bilden den gemeinsamen Vertrag. Die Stereo-Summe eines fertigen Mixes liegt außerhalb des vorgesehenen Eingangsmaterials.

## Ausgangsevidenz und offene Abnahme

Die folgenden Messungen stammen vom vorausgehenden Prototyp 0.1.0 am 30. Dezember 2026. Sie sind Referenzwerte für spätere Revisionen.

- Der damalige Linux-VST3-Build bestand 47 von 47 Steinberg-Validator-Tests. Der End-to-End-Test mit einem unabhängigen Host prüfte trockenen Durchgang, Stille, simulierte Frikative, Blockgrößen sowie die Drittel-Teiltöne. Beim Entladen meldete DPF in diesem Host eine Referenzzählerwarnung.
- Beim 240-Hz-Testvokal und 48 kHz lag die zusammengefasste Leistung der Zwischenharmonischen des Drittelrasters relativ zu den ursprünglichen Harmonischen bei −32,0 dB mit 40 % und −6,8 dB mit 100 %. Beim Übergang von einem Testvokal zu hochpassgefiltertem Rauschen betrug die Fehlerenergie ab 35 ms nach dem Wechsel −122,9 dB relativ zum Rauschsegment. Beide Werte sind an diese Testsignale gebunden.
- Ein unter Linux gebautes ARM64-macOS-Bundle wurde strukturell geprüft und ad hoc signiert. Native Host-Abnahme auf allen drei Zielplattformen und eine verblindete Prüfung der Natürlichkeit anhand gepaarter Gesangstakes stehen für den Ausgangsstand aus.

Für den Repository-Start wurden zusätzlich beide Windows-Module aus demselben DSP- und Adapter-Stand unter Linux crosskompiliert. Die erzeugten PE32+-DLLs haben die Maschinenkennungen `0x8664` (x64) und `0xAA64` (ARM64) und exportieren jeweils `GetPluginFactory`, `InitDll` und `ExitDll`. Die CI baut Plattform und Validator nochmals nativ. Auf Windows ARM64 laufen der native DSP-Test und Steinbergs ARM64-Validator. Die vollständige spektrale End-to-End-Abnahme im ARM64-Host bleibt eine erste Aufgabe, da für die gepinnte Pedalboard-Version kein passendes Windows-ARM64-Wheel vorliegt.

## Erste Codex-Aufgabe und nächste Meilensteine

**1. Den unveränderten Klang auf allen drei Zielplattformen reproduzierbar prüfen.** Je einen nativen Build auf macOS ARM64, Windows x64 und Windows ARM64 aus einem frischen Checkout erzeugen. Architektur des tatsächlichen Modul-Binaries prüfen. Steinberg-Validator und End-to-End-Signaltest gegen genau dieses Bundle in einem Prozess der Zielarchitektur laufen lassen. Falls für Windows ARM64 ein Python-Host fehlt, dieselben Testsignale und Kriterien mit einem nativen ARM64-VST3-Testhost ausführen. Je Lauf Commit, Hostarchitektur, Build-Konfiguration, Testprotokoll und packbares Bundle zusammenhalten. Die Entladewarnung mit wiederholtem Laden und Entladen eingrenzen und ihr Auftreten dokumentieren. Eine bestandene DAW-Prüfung benötigt einen tatsächlichen Durchlauf in der betreffenden DAW.

| Prüffall | Akzeptanz für den ersten Arbeitsschritt |
|---|---|
| 44,1 / 48 / 96 kHz, Regler 0 % | Nach Host-Latenzausgleich identische Samples. |
| Stille und trockener Frikativ, 100 % | Stille bleibt still. Beim isolierten synthetischen Zischlaut liegt die Differenzenergie unter −45 dB relativ zum Eingang. Nach einem Vokal liegt sie ab 35 ms im synthetischen Frikativ unter −40 dB. |
| Testvokale bei 120 / 240 / 450 Hz | Bei 100 % liegt die Verhältniszahl für die Drittel-Zwischenharmonischen über −38 dB und mindestens 3 dB über der 40-%-Stellung. Schwellen beziehen sich auf die festen Fixtures. |
| Gleiche Eingabe, Blockgröße 32 und 1024 | Maximale Sample-Abweichung unter 0,00001. Der Effekt produziert endliche Samples. |
| Automation und Projektzustand | Eine hörbare Fahrt von 0 über 50 auf 100 % lässt sich abspielen. Nach Speichern und Wiederöffnen bleibt der eingestellte Parameterwert erhalten. Scan, Insert, Render und erneutes Öffnen je Zielplattform protokollieren. |

**2. Mit echtem Gesang entscheiden.** Dieselbe Person singt kurze Phrasen jeweils clean und natürlich rau ein. Gehaltene Vokale, Vibrato, Glissando, Sprünge sowie Wechsel von S-, Sch- und T-Lauten auf Vokale abdecken. Für dieselben Clean-Takes Fassungen bei 0, 40 und 100 % rendern und in der Lautheit angleichen. In zufälliger Reihenfolge getrennt bewerten, ob der Growl zur Stimme gehört, ob die Melodienote stabil bleibt und an welchen Silben Artefakte auffallen. Den natürlichen Take als Stilreferenz hören. Pro Aufnahme und Reglerstellung die Zeitpunkte und die Art der Fehler festhalten.

**3. Nach Befund verfeinern.** Fallen die Tonwechsel auf, die Perioden- und Phasennachführung zuerst untersuchen. Klingt die zweite Pulsation wie eine separate Bassstimme, festes 1:3 gegen einen Übergang zwischen 1:2 und 1:3 mit begrenzter Eigenfrequenz vergleichen. Mit identischen Gesangstakes und gleichem Pegel entscheiden, ob die zusätzliche Modellkomplexität einen hörbaren Vorteil bringt.
