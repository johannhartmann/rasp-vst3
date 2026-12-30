# Dritte Hörserie · Automatische Akzente

**Nachtrag zum Rattle** – [zwei neue Fassungen und deren Hörvergleich](RATTLE.md)
ergänzen die ursprünglichen Varianten. Die Zahlen im folgenden Protokoll
beschreiben den damaligen Stand.

[Hörseite für neun Stimmen](../build/phrase-motion/index.html) ·
[30 Sekunden Original und Automatik](../build/phrase-motion/Automatik.wav) ·
[Sieben Klangfarben auf derselben Schlussnote](../build/phrase-motion/Farben.wav)

**Meine Wahl ist die Automatik aus Rasp und Growl.** Auf der hohen Schlussnote
höre ich die raue Kante im Vokal deutlich, mit freiem Anfang und weichem Ausklang.
Bei den schnellen Wechseln ist die Automatik gelegentlich zu zurückhaltend.
Für die luftige Stimme würde ich weiterhin die gezielte Handfassung wählen.

## Was beim Hören auffällt

| Aufnahme und Stelle | Höreindruck der letzten Fassung |
|---|---|
| EMVD 3 High, 10,5–13,9 s | Das Rollen kommt etwas nach dem Vokaleinsatz, die feinere Kante bleibt beim Übergang hörbar. Am Ende wird der Ton wieder klar. |
| EMVD 11 Mid, 1–4,4 s | Die beiden gehaltenen Vokale bekommen mehr Druck, die Trennung dazwischen bleibt klar. Solo-Growl klingt stellenweise summend. |
| EMVD 20 Mid, 0–4,5 s | Die kurzen Auftaktsilben bleiben gut verständlich. Bei der Handfassung gefällt mir der gezieltere Wechsel der Stärke. |
| EMVD 24 High, 0–4,5 s | Beim Sprung nach oben bleibt der Vokal erkennbar. Das Ende der ersten Teilphrase bekommt eine deutliche raue Kante. |
| EMVD 8 High, 17–27 s | Bereits sehr eindringlicher Gesang. Wenig Eingriff in der schnellen Passage, deutliches Reiben am Schluss. Hier gefällt mir Rasp besser als zusätzliches Rattle. |
| EMVD 18 High, 0–6 s | Viele kurze Silben. Die Artikulation bleibt klar, das Rattle bleibt fast ganz aus. |
| Weiche Stimme, 3,3–6,6 s | Die leise Luft bleibt erhalten, die langsamen Rattle-Gruppen klingen für mich zu flatterig. |
| Ah, 0–2,49 s | Das Vibrato bleibt eine einzige Geste. Rattle bewegt sich auf dem stehenden Ton noch regelmäßiger als in den CVT-Vorlagen. |
| EMVD 2 Low, 10,9–13,9 s | Die Eigenrauigkeit dominiert. Wegen des sprechnahen Gesangs ist die Stelle für mich nur eine Zusatzprüfung. |

Creaking sitzt an den Rändern und ist bei der hohen Schlussnote zurückhaltend.
Stärkeres Knarren zog dort den Ton zu oft nach unten. Die zweite Rattle-Option
fasst die schnellen Kontakte zu langsameren Gruppen zusammen und verschiebt die
Resonanzanteile. Sie erinnert mich auf der langen hohen Note stärker an die
CVT-Beispiele. Deren extreme Klangwechsel erreicht sie nicht. Beide Optionen
bleiben separat. Kein CVT-Ton wird den Stimmen beigemischt.

## Gegenproben und Entscheidungen

Zwei verdeckte Vergleiche mit der vorigen Mischung und der Handfassung halfen
beim Abstimmen. Die Ausschnitte waren bereits bekannt. Pro Durchgang habe ich
jeweils eine Fassung bevorzugt. Diese Kontrollen der Zwischenstände sind kein
unabhängiger Hörtest der letzten Fassung.

| Ausschnitt | Erste Auswahl | Zweite Auswahl |
|---|---|---|
| EMVD 3 High ab 9,4 s | Handfassung | Automatik |
| EMVD 11 Mid ab 0 s | Handfassung | Frühere Mischung |
| EMVD 20 Mid ab 0 s | Frühere Mischung | Handfassung |
| Weiche Stimme ab 3,3 s | Handfassung | Handfassung |
| Ah ab 0 s | Automatik | Automatik |

Der erste Entwurf teilte das Ah an sieben Pegelbewegungen in sieben Abschnitte.
Inzwischen braucht ein innerer Schnitt einen hinreichend tiefen Pegelabfall.
Bei kurzzeitigen Oktavsprüngen wird nur die Segmentierung stabilisiert.
Die Automatik bevorzugt längere, tragfähige Vokale und lässt eine schwache
Silbe vor einem stärkeren Ton zurücktreten. Der Growl setzt im ersten Teil
des Akzents ein und weicht dann dem Rasp. Die Gewichtung berücksichtigt die
Verteilung der Eingangsenergie. Eine Begrenzung der zusätzlichen Energie
arbeitet lokal und über den gesamten Take. Diese letzte Änderung brachte bei
EMVD 8 High die Tracker-Übereinstimmung für Rattle von etwa 85 auf 94,5 %.

## Prüfung und Grenzen

Alle 63 Einzelfassungen und beide Montagen wurden über 16-kHz-Monokopien
gehört. Für drei Ausschnitte der Automatik wurden zusätzlich vier Sekunden je
Stimme mit 48 kHz zugeführt. Damit ist der volle Frequenzbereich nicht über
alle Takes geprüft. Die Exporte liegen bei 48 kHz mono und 24 Bit.
Die Gesamtaufnahmen sind auf −26 LUFS angeglichen. Der höchste mit vierfacher
Überabtastung geschätzte Einzeldateipegel liegt bei −3,89 dBTP. Die Montagen
übernehmen den Gain der Gesamtaufnahmen mit kurzen Blenden an den Schnitten.

[Messungen der sechs Grundfassungen](../build/phrase-motion/manifest.json) ·
[Zusatzprüfung der Rattle-Gruppen](../build/phrase-motion/gruppen.json)

Die Automatik erreicht je nach Stimme rund 90–100 % Übereinstimmung innerhalb
von 50 Cent auf den zuverlässigen Eingangsfenstern. Bei Creaking sinkt die
Übereinstimmung bis auf 65 %. Das beabsichtigte Halbraster kann die Schätzung
auf die Unteroktave ziehen. Dieser Test misst keine wahrgenommene Natürlichkeit.
Die Kurven auf der Hörseite zeigen die Steuerung der einzelnen Effektanteile.
Die Dateien controls.csv enthalten die Werte vor der festen Dosierung der
Einzelvarianten und die beiden Verläufe der Automatik im Millisekundenraster.

Der Renderer prüft digitale Stille, reproduzierbare Ergebnisse, Nullstellung,
unabhängige Dosierung, die zusammenhängende Ah-Geste, unveränderte abgewiesene
Samples, Länge, Endlichkeit, Quellprüfsummen und die erneut eingelesenen WAVs.
Die Zusatzvariante hat eigene Pegel-, Längen- und Prüfsummentests.
Die Playerdateien und die JavaScript-Syntax wurden geprüft. Die Oberfläche
wurde nicht im Browser abgenommen. Alles bleibt offline. Das Modell nutzt
zukünftige Samples, der VST3-Code blieb unverändert. Kein nativer Hosttest.

## Reproduktion

Mit den vorhandenen lokalen Quelldateien und der Forschungsumgebung vom Projektstamm aus ausführen.

```powershell
.venv-research\Scripts\python.exe research\render_phrase_motion.py
.venv-research\Scripts\python.exe research\rattle_groups.py
.venv-research\Scripts\python.exe research\render_rattle.py
.venv-research\Scripts\python.exe research\phrase_comparison.py
```

[Steuerung und DSP](phrase_motion.py) · [Renderer](render_phrase_motion.py) ·
[Rattle-Gruppen](rattle_groups.py) · [Hörseite](phrase_comparison.py)

Die [zweite Serie](VOCAL_MOTION.md) liefert die optionalen Handfassungen und
früheren Mischungen. Quellen sind das Projekt-Ah von hy96 und die weiche
Stimme von buggly, beide CC0, sowie die bereitgestellten ClearVoice-Aufnahmen
von Singer 2 Low, 3 High, 11 Mid, 20 Mid, 8 High, 18 High und 24 High aus
[EMVD 1.0](references/EMVD_ANALYSIS.md) von Modan Tailleur, Julien Pinquier,
Laurent Millot, Corsin Vogel und Mathieu Lagrange, DOI 10.5281/zenodo.8406322,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Die Bearbeitungen
umfassen die beschriebenen Effekte, Pegelanpassung und Ausschnitte.
Die [CVT-Dateien](references/cvt/README.md) dienen als Hörreferenzen.
