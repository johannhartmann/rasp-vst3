# Zweite Hörserie – Rasp und melodischer Growl

[30 Sekunden vorher und nachher](../build/vocal-motion/Vorher-Nachher.wav) ·
[Hörseite mit allen Fassungen](../build/vocal-motion/index.html) ·
[Reglerverläufe](../build/vocal-motion/akzente.json)

**Meine Wahl als Assistent sind die gezielt gesetzten Akzente.** Am besten
gelingt mir die hohe Schlussnote. Der Ton bleibt anfangs frei, bekommt im
offenen Vokal erst ein tieferes Rollen und dann eine hellere, körnige Kante.
Die Linie bleibt bis in den Ausklang verständlich. Bei der durchgängigen
Mischung trägt fast jede Silbe dieselbe Färbung. Das klingt für mich weniger
wie eine gesungene Entscheidung.

| Beginn Original / bearbeitet | Stelle und Höreindruck |
|---|---|
| 0 / 5 s | EMVD 3 High ab 9,65 s. Das Rollen setzt in der langen Note ein, die Stimme löst sich am Ende wieder daraus. Für mich die beste Annäherung an den Wechsel in den CVT-Growls. |
| 10 / 15 s | EMVD 11 Mid ab 0,05 s. Erst eine körnige Kante, dann ein tieferer Akzent auf der zweiten gehaltenen Silbe. Die zweite Stelle klingt bei voller Growl-Dosierung für mich noch etwas summend. |
| 20 / 25 s | EMVD 20 Mid ab 0,05 s. Kurze Schärfe am Ende der ersten Zeile, deutlich weniger Eingriff auf den schnellen Silben. |

Die 4,5-s-Ausschnitte übernehmen den konstanten Gain der vollständigen
Aufnahmen. Jeder endet mit einer kurzen Blende und einer halben Sekunde Pause.
Alle sechs Akzentfassungen verwenden von Hand gewählte Zeitfenster und zwei
unabhängige Regler. Die Dateien `blend.wav` zeigen die automatische Steuerung
bei konstanten Reglerwerten von 0,61 Rasp und 0,48 Growl. Das sind lineare
Faktoren des Forschungsmodells, keine Prozentwerte des VST3.

## Was die Iterationen geändert haben

1. Direktes Modulieren des Vokals machte den Effekt hörbar, erzeugte am Ah ein Brummen.
2. Verschiebung und Modulation des LPC-Residuums banden die Rauigkeit enger an die Formanten. Große Zeitverschiebungen klangen hohl.
3. Kleinere Verschiebungen und eine Gewichtung nach lokaler Vokalstärke halfen der leisen Stimme.
4. Kürzere unregelmäßige Bewegungen ergaben eine hellere Körnung. Rattle setzte teils zufällig mitten im Wort ein.
5. Aufbau im Inneren stimmhafter Regionen ließ den Anfang frei. Einzelne Impulse hatten zu hohe Spitzen.
6. Ein geglättetes Pegellimit nur auf dem Effektanteil kontrollierte diese Spitzen. Creaking zog einige lange Vokale noch zu oft in die Unteroktave.
7. Weniger Halbraster beim Rasp, variableres Rollen, Creaking an den Rändern und zeitlich begrenzte Rattle-Gruppen trennten die Klänge deutlicher.
8. Manuell gezeichnete Akzente auf allen sechs Stimmen. Das Timing macht für meinen Eindruck den größten musikalischen Unterschied.

Für die endgültige Variante habe ich beim verdeckten Hören zuerst die
Positionen von Original, Rasp und Growl notiert. Je vier Ausschnitte in
zufälliger Reihenfolge, die Kombination war die vierte Möglichkeit.

| Stimme | Tatsächliche Reihenfolge | Geschätzt Original / Rasp / Growl |
|---|---|---|
| Mid 11 | Growl, Original, Rasp, Mischung | 2 / 3 / 1 |
| Mid 20 | Original, Rasp, Growl, Mischung | 1 / 2 / 3 |
| High | Original, Growl, Rasp, Mischung | 1 / 3 / 2 |
| Weich | Original, Growl, Rasp, Mischung | 1 / 4 / 2 |
| Ah | Mischung, Growl, Rasp, Original | 4 / 3 / 2 |

Die fünf Originale habe ich erkannt. Bei der weichen Stimme verwechselte
ich Rasp und Mischung. Ein Durchgang mit bekannten Ausschnitten ist kein
unabhängiger Hörtest. Die tiefe EMVD-Phrase ist mir schon trocken zu
sprechnah und rau für einen primären Melodievergleich. Am gehaltenen Ah
klingt der Growl noch regelmäßiger als beim gesungenen CVT-Beispiel. Creaking
und Rattle bleiben experimentelle Akzente. Die Rattle-Schläge sind für
mich noch weniger variabel als in den kräftigeren CVT-Passagen.

## Signalkette und Prüfung

Der Originalpfad bleibt erhalten. Das Modell verschiebt und gewichtet die
Anregung der Stimme nach inverser Filterung. Die lokalen LPC-Filter stellen
die Resonanzen wieder her. Ein heller Anteil aus derselben Stimme und die
bearbeitete Anregung werden dosiert zugemischt. Die Regler steuern getrennte
Differenzsignale. Zufallsverläufe mit festem Startwert verändern nur die
Steuerung. Es wird kein CVT-Audio in den Gesang gemischt.

Alle 36 Einzelfassungen und sechs Akzentfassungen wurden auf −26 LUFS
angeglichen und nach PCM24-Export erneut gemessen. Die frühere Serie lag bei
−23 LUFS. Für einen direkten Vergleich der Serien die ältere um 3 dB absenken.
Gehört wurden die vollständigen Stimmen über 16-kHz-Monokopien, die Exporte
liegen in 48 kHz mono vor. Der Bereich oberhalb 8 kHz ist klanglich ungeprüft.

[Messungen und Prüfsummen](../build/vocal-motion/manifest.json) ·
[Erste drei Teiltöne](../build/vocal-motion/partials.json).
Auf der automatischen Mischung stimmt der Tracker in rund 94–98 % der
zuverlässigen Eingangsfenster innerhalb 50 Cent überein. Bei Creaking
unterschreitet die Übereinstimmung auf der weichen Stimme 61 %. Die zusätzliche
Prüfung misst die Energie am trockenen Grundton und seinen nächsten beiden
Vielfachen in 50-ms-Fenstern, gewichtet mit einem Hann-Fenster. Nur zuverlässige
Fenster oberhalb 1 % der maximalen trockenen Dreiteiltonenergie zählen.
Bei der Mischung sinkt die Summe im Median je Stimme um rund 0,4–1,2 dB.
Die Messungen beziehen sich auf die festen Einstellungen. Sie entscheiden
weder über die wahrgenommene Note noch über Natürlichkeit.

Der Renderer prüft zusätzlich Stille, ungerade Samplezahl, Nullstellung,
Reproduzierbarkeit, unveränderte abgewiesene Bereiche, unabhängige
Summierung, einen neutralen LPC-Durchlauf und die Quellprüfsummen. Das
Verfahren braucht künftige Samples. Der Echtzeitpfad ist unverändert.
Es gab keinen nativen Build oder VST3-Hosttest.

## Reproduktion

Mit den lokalen Quellen und der bestehenden Forschungsumgebung vom Projektstamm aus ausführen.

```powershell
.venv-research\Scripts\python.exe research\render_vocal_motion.py
.venv-research\Scripts\python.exe research\check_motion.py
.venv-research\Scripts\python.exe research\motion_comparison.py
```

[Modell](vocal_motion.py) · [Render und Tests](render_vocal_motion.py) ·
[Akzentautomation](motion_accents.py) · [Teiltontest](check_motion.py) ·
[Hörseite](motion_comparison.py)

Quellen sind der Projektvokal von hy96 und die weiche Aufnahme von buggly
(beide CC0, [Quellenliste](references/README.md)), dazu die bereitgestellten
ClearVoice-Aufnahmen von Singer 2 Low, 3 High, 11 Mid und 20 Mid aus
[EMVD 1.0](references/EMVD_ANALYSIS.md) von Modan Tailleur, Julien Pinquier,
Laurent Millot, Corsin Vogel und Mathieu Lagrange, DOI 10.5281/zenodo.8406322,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Bearbeitungen
umfassen die hier beschriebenen Effekte, Lautheitsanpassung und Ausschnitte.
Die [CVT-Aufnahmen](references/cvt/README.md) dienen ausschließlich als Hörreferenzen.
