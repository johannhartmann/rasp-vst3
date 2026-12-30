# Rattle auf gesungenen Vokalen

[60 Sekunden Vergleich](../build/phrase-motion/Rattle-AB.wav) ·
[Hörseite mit neun Stimmen](../build/phrase-motion/index.html) ·
[Messwerte und Prüfsummen](../build/phrase-motion/rattle.json)

**Meine Wahl ist „Rattle · melodisch“.** Auf der langen Schlussnote von EMVD 3
High bleibt der Vokal erkennbar, während sich das Rollen zu einzelnen rauen
Akzenten öffnet. „Markant“ gibt den Schlägen mehr Gewicht. Auf dem Ah wirkt
das phasenweise noch nasal. Auf den weichen oder kurzen Tönen fällt die neue
Bearbeitung sehr dezent aus. Das extreme Umschlagen der CVT-Vorlagen bleibt
ein anderes Klangbild.

| Aufnahme | Original | Frühere Gruppen | Melodisch | Markant |
|---|---:|---:|---:|---:|
| EMVD 3 High ab 9,65 s | 0 s | 5 s | 10 s | 15 s |
| EMVD 11 Mid ab 0,05 s | 20 s | 25 s | 30 s | 35 s |
| Weiche Stimme ab 2,62 s | 40 s | 45 s | 50 s | 55 s |

Jede Stelle dauert 4,5 s mit kurzen Randblenden und 0,5 s Pause. Der Gain
kommt von den vollständigen Takes bei −26 LUFS. Besonders gut ist der
Unterschied der bisherigen Gruppen zu den neuen Akzenten bei 5–20 s hörbar.

## Was die Änderung motiviert hat

Im männlichen CVT-Rattle liegen ab etwa 2,7 s mehrere starke Akzente der
oberen Mitten ungefähr 0,2 s auseinander. Gleichzeitig liegt die schnelle
Modulation in einem der untersuchten Fenster bei rund 71–80 Hz. In der
weiblichen Aufnahme liegen in der rauen Passage starke Frequenzanteile um
3,3 kHz und später um 1,5 kHz. Die alte Gruppenfassung betonte in der hohen
EMVD-Schlussnote dagegen hauptsächlich Energie unter 1,4 kHz.
Diese Beobachtungen motivieren zwei Zeitskalen und bewegliche Resonanzen.
Die Stimmen und Vokale sind verschieden. Das ist keine physiologische Messung.

Die ersten Versuche klangen auf geschlossenen Vokalen wie ein zusätzliches
nasales „Ha“. Der aktuelle [DSP](rattle_motion.py) passt den Resonanzanteil
an die vorhandenen Obertöne an. Die Stimme liefert das gesamte Klangmaterial.
Eine schnelle, unregelmäßige Bewegung um 73 Hz setzt zuerst ein. Langsamere
Gruppen um 5–9 Hz entwickeln sich im längeren Vokal, die Resonanzen bewegen
sich mit. Bei starken tiefen Teiltönen nimmt die Zumischung ab.
Die gemeinsame Akzentkurve stammt aus der [dritten Hörserie](PHRASE_MOTION.md).
Die bisherigen vier Effektmodelle und die Rasp/Growl-Automatik bleiben erhalten.

## Hörkontrolle und Grenzen

Alle 18 neuen vollständigen Fassungen und die Montage wurden auf Mono-Hörkopien
mit 16 kHz abgehört. Der Bereich über 8 kHz wurde klanglich nicht geprüft.
Im verdeckten Durchgang habe ich unter vier zufällig sortierten Alternativen
jeweils „Melodisch“ bevorzugt. Die Ausschnitte waren bereits bekannt, jeweils
nur ein Durchgang. Auf der weichen Stimme ist das vor allem eine Präferenz
für den geringsten Eingriff.

| Ausschnitt | Reihenfolge beim Hören | Wahl |
|---|---|---:|
| Ah 0–2,49 s | Bisher, Gruppen, Markant, Melodisch | 4 |
| EMVD 3 High 10,05–13,85 s | Markant, Gruppen, Melodisch, Bisher | 3 |
| EMVD 11 Mid 0,4–4,6 s | Markant, Melodisch, Bisher, Gruppen | 2 |
| Weiche Stimme 0,13–3,13 s | Gruppen, Markant, Bisher, Melodisch | 4 |
| EMVD 8 High 9,85–13,65 s | Markant, Melodisch, Gruppen, Bisher | 2 |

Die Übereinstimmung des Trackers mit dem trockenen Eingang innerhalb von
50 Cent liegt bei „Melodisch“ je nach Stimme bei 91,5–100 %, bei „Markant“
bei 87,8–100 %. Das ist ein Warninstrument für Tonhöhenabweichungen.
Am Ah stieg der Wert bei „Melodisch“ mit dem Schutz der tiefen Teiltöne von
64,1 auf 94,2 %. Die Exporte liegen in 48 kHz mono PCM24 vor. Der höchste
geschätzte True Peak der neuen Einzelfassungen liegt bei rund −5 dBTP.
Geprüft sind auch Stille, Nullstellung, Reproduzierbarkeit am Ah,
Quellprüfsummen, unveränderte abgewiesene Bereiche, Länge und PCM-Rücklesen.
Die Playerdateien und die JavaScript-Syntax wurden geprüft, die Oberfläche
wurde nicht im Browser abgenommen. Kein Echtzeit-Port oder VST3-Hosttest.

## Reproduktion

Nach dem Grundrender und den bisherigen Gruppen der dritten Serie ausführen.

```powershell
.venv-research\Scripts\python.exe research\render_rattle.py
.venv-research\Scripts\python.exe research\phrase_comparison.py
```

[Quellen und Lizenzen der Stimmen](PHRASE_MOTION.md) ·
[CVT-Hörreferenzen](references/cvt/README.md) · [Renderer](render_rattle.py).
Die neuen Fassungen ergänzen die Aufnahmen um die beschriebene Bearbeitung
und den Lautheitsabgleich. Die CVT-Referenzen bleiben separat.
