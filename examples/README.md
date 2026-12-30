# Rasp hören

[Rasp-0.1-vs-0.2.wav](Rasp-0.1-vs-0.2.wav) enthält zwei kurze, reale Mono-Aufnahmen. Für jeden Durchgang wurde dasselbe Original frisch durch die jeweilige VST3-Version gerendert. Beide 50-%-Durchgänge zeigen, was sich beim gleichen Reglerstand zwischen den Versionen geändert hat. Bei 100 % lässt sich die zweite Pulsation mit der Rauigkeit bei 50 % vergleichen.

| Aufnahme | Trocken | 0.1.0 bei 50 % | 0.2.0 bei 50 % | 0.2.0 bei 100 % |
| --- | ---: | ---: | ---: | ---: |
| Gehaltenes „Ah“ | 0,00 s | 2,71 s | 5,43 s | 8,14 s |
| Gesprochenes „Sonnenwende“ | 11,18 s | 12,63 s | 14,07 s | 15,52 s |

Die integrierte Lautheit jeder Version wurde an den trockenen Take angepasst. Beim „Ah“ beträgt die Korrektur für 0.1.0 bei 50 % +0,11 dB und für 0.2.0 bei 50 % −1,55 dB. Beim „Ah“ lohnt es sich, auf eine tiefe zweite Note zu achten. Beim Wort hört man vor allem den Übergang von den Konsonanten zu den Vokalen. Ob der mittlere Bereich wie natürlich gesungener Soul-Rasp klingt, erfordert zusätzlich den Vergleich mit einer entsprechend gesungenen Phrase.

[Rasp-Hoervergleich.wav](Rasp-Hoervergleich.wav) ist der ursprüngliche Hörvergleich des Prototyps **0.1.0**. Er enthält pro Aufnahme 0 %, 50 % und 100 % und bleibt als historisches Beispiel erhalten.

## Mit eigenen Takes nachbauen

Benötigt werden Python mit `numpy`, `scipy`, `pedalboard`, FFmpeg im Suchpfad und zwei VST3-Builds derselben Architektur wie der Host. Das Skript kann auch eigene Aufnahmen anstelle der mitgelieferten WAVs einlesen. FFmpeg dekodiert auf Mono bei 48 kHz. Für den Lautheitsabgleich sollte jeder Take mindestens 400 ms messbares Audiomaterial enthalten. Der Export enthält für jeden Take das Original, die beiden Varianten beim gewählten Prozentwert und zum Abschluss die neue Version bei 100 %. Beim Vergleich auf 100 % entfällt der doppelte Durchgang.

```sh
python examples/compare.py build-old/bin/Rasp.vst3 build-new/bin/Rasp.vst3 vergleich.wav examples/input/ahh.wav examples/input/word.wav --percent 50
```

Das Skript misst integrierte Lautheit und True Peak mit FFmpeg. Es wendet pro Variante ausschließlich eine konstante Pegelkorrektur für die Montage an. Falls erforderlich, senkt es anschließend den ganzen Vergleich für 1 dB True-Peak-Reserve ab. Das am Regler eingestellte Verhältnis des Effekts zur Stimme bleibt dabei erhalten. Die Konsole zeigt Zeitmarken, Eingangslautheit der Montage und angewendete Pegelkorrektur. Das Ausgabeformat ist PCM-WAV mit 48 kHz, Mono und 16 Bit.

## Aufnahmen

| Lokaler Eingang | Urheber und Quelle | Herkunft der Vergleichsdatei |
| --- | --- | --- |
| [ahh.wav](input/ahh.wav) | „ahh.wav“, hy96, [Freesound 48171](https://freesound.org/people/hy96/sounds/48171/) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | Öffentliche HQ-Vorschau, für die Wiedergabe in PCM bei 48 kHz dekodiert. |
| [word.wav](input/word.wav) | „Sonnenwende“, Sebastian Wallroth, [Lingua Libre / Wikimedia Commons](https://commons.wikimedia.org/wiki/File:LL-Q188_\(deu\)-Sebastian_Wallroth-Sonnenwende.wav) · [CC0](https://creativecommons.org/publicdomain/zero/1.0/) | Sprachaufnahme bei 48 kHz für den Konsonanten-Vokal-Vergleich. |
