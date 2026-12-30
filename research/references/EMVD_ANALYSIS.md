# EMVD: erste Referenzauswertung

Stand: 30.12.2026. Das vom Nutzer bereitgestellte Archiv stimmt mit der
veröffentlichten MD5-Prüfsumme `179f9d3aca33d1f4fb6b3d3c47192e73` überein.
Alle 1.068 in den Metadaten gelisteten WAVs sind unter `emvd/` entpackt;
`emvd/index.json` dokumentiert Archivpfade und SHA-256-Prüfsummen.
Archiv, entpackte WAVs und generierte Ergebnisse werden von Git ignoriert.

## Hörvergleich

[Gesamtvergleich, 27,8 Sekunden](../../build/emvd-analysis/00_EMVD_Clean-Growl_4-Paare.wav) ·
[vollständige Messwerte und Grafiken](../../build/emvd-analysis/README.md).

Jeweils drei Sekunden Clean, 0,35 Sekunden Pause, drei Sekunden Death Growl.
Zwischen den Paaren liegen 0,8 Sekunden Pause. Alle Ausschnitte haben −23 LUFS;
kein Limiter, Kompressor oder Pitch-Shifting. Nur zentrale Ausschnitte,
5-ms-Randblenden und konstanter Gain. Originale bleiben unverändert.

| Paar | Stimme / Register | Clean beginnt | Growl beginnt | Einzeldatei |
| --- | --- | --- | --- | --- |
| A | Singer 2 / Low | 0,00 s | 3,35 s | [A hören](../../build/emvd-analysis/01_Singer2_Low_clean-growl.wav) |
| B | Singer 2 / Mid | 7,15 s | 10,50 s | [B hören](../../build/emvd-analysis/02_Singer2_Mid_clean-growl.wav) |
| C | Singer 3 / Low | 14,30 s | 17,65 s | [C hören](../../build/emvd-analysis/03_Singer3_Low_clean-growl.wav) |
| D | Singer 3 / Mid | 21,45 s | 24,80 s | [D hören](../../build/emvd-analysis/04_Singer3_Mid_clean-growl.wav) |

## Messbefund, ausdrücklich kein Hörurteil

Die Audioausgabe wurde versucht, die Sitzung unterstützt jedoch keine für den
Assistenten wahrnehmbare Audioeingabe. Deshalb keine Behauptung über gehörte
Natürlichkeit, Stiltreue oder Artefakte. Cubase Pro 16 wurde nur auf Erreichbarkeit
geprüft; sämtliche Verarbeitung erfolgte offline, ohne Änderungen am DAW-Projekt.

- Alle acht ausgewählten Originale: 48 kHz, Mono, PCM24, Autorenbewertung 2.
- Keine Originalsamples mit Betrag ≥ 0,999. Das schließt analoge Übersteuerung
  oder bereits abgesenktes Clipping nicht aus.
- Die Original-Lautheit liegt zwischen −34,5 und −16,0 LUFS; ein unangeglichener
  Vergleich wäre stark vom Aufnahmepegel beeinflusst.
- In den exportierten Ausschnitten ist −23 LUFS nach erneutem Einlesen auf
  weniger als 0,05 LU genau bestätigt. Der höchste mit vierfacher Überabtastung
  geschätzte True Peak liegt bei −9,26 dBTP; es besteht reichlich Aussteuerungsreserve.
- Die betrachteten Spektrogramme zeigen bei Clean schmale, zusammenhängende
  Harmonische, bei Death Growl breitere und weniger regelmäßige Strukturen.
- Der Median der normalisierten Autokorrelation beträgt in den Clean-Ausschnitten
  0,971–0,985, in den Growl-Ausschnitten 0,412–0,653. Methode: 80-ms-Fenster,
  10-ms-Schritte, Signalband 50–1500 Hz. Diese Werte sind methodenabhängige
  Periodizitätsmaße, keine Natürlichkeitsskala.
- Die ACF-Frequenzkandidaten bei Growl sind mehrdeutig und können Resonanzen
  oder Unterperioden verfolgen. Kein belastbarer Nachweis gleicher Melodienote
  oder einer festen 1:2-/1:3-Kopplung. Gleiche Registerlabels sind keine Pitch-Paare.

## Konsequenz für das Klangziel

Johanns Hörurteil: Die Growls sind zu extrem; die melodische Stimme soll
erhalten bleiben. Die vier EMVD-Paare sind damit keine positiven Klangziele,
sondern dokumentieren die zu weit gehende Extremrichtung.

Als Nächstes Creaking, Distortion, Rattle und melodischen CVT-Growl vergleichen.
Die [CVT-Auswahl](cvt/README.md) ist vorbereitet; die Audiodateien fehlen noch
lokal. Vor weiteren DSP-Änderungen eine Referenz mit klar erhaltener Melodienote
und zur Stimme gehörender Rauigkeit auswählen.

## Reproduzieren

```powershell
python -m venv .venv-research
.venv-research\Scripts\python.exe -m pip install -r research/requirements-analysis.txt
.venv-research\Scripts\python.exe research/extract_emvd.py
.venv-research\Scripts\python.exe research/analyze_emvd.py
```

`analysis.json` enthält Original-Prüfsummen, Parameter, Pegel, Spektralbandanteile,
Periodizitätskandidaten und Paketversionen. `timeline.csv` enthält die exakten
Original- und Vergleichszeitpunkte. Dateiformat, endliche Samples, Länge,
Aussteuerung und Lautheitsabgleich werden im Renderer geprüft. Kein DSP-Code
wurde verändert; deshalb keine neuen VST3-/CTest-Abnahmen behauptet.

Quelle: Modan Tailleur, Julien Pinquier, Laurent Millot, Corsin Vogel und
Mathieu Lagrange, [EMVD 1.0](https://zenodo.org/records/8406322),
DOI 10.5281/zenodo.8406322, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Änderungen der Hörkopien sind oben dokumentiert. Keine Billigung durch die
Urheber impliziert.
