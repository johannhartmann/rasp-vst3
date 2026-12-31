# EMCD: first reference evaluation

Status: 30.12.2026. The archive provided by the user agrees with the
published MD5 checksum `179f9d3aca33d1f4fb6b3d3c47192e73` Consensus.
All 1,068 WAVs listed in the metadata are under `emvd/` unpacked;
`emvd/index.json` Documents archive paths and SHA-256 checksums.
Archive, unpacked WAVs and generated results are ignored by Git.

## Listening comparison

[Overall comparison, 27.8 seconds](../../build/emvd-analysis/00_EMVD_Clean-Growl_4-Pairs.wav) ·
[Complete measurements and graphs](../../build/emvd-analysis/README.md).

Three seconds of clean, 0.35 seconds of rest, three seconds of death growl.
Between the pairs there is a 0.8 second pause. All sections have −23 LUFS;
No limiter, compressor or pitch shifting. only central sections,
5ms edge apertures and constant gain. Originals remain unchanged.

| Pairs | Voice/register | Clean starts | Growl begins | Individual file |
| --- | --- | --- | --- | --- |
| A | Singer 2 / Low | 0,00 s | 3,35 s | [A Listening](../../build/emvd-analysis/01_Singer2_Low_clean-growl.wav) |
| B | Singer 2 / Mid | 7,15 s | 10,50 s | [B Listening](../../build/emvd-analysis/02_Singer2_Mid_clean-growl.wav) |
| C | Singer 3 / Low | 14,30 s | 17,65 s | [C listening](../../build/emvd-analysis/03_Singer3_Low_clean-growl.wav) |
| D | Singer 3 / Mid | 21,45 s | 24,80 s | [D Listening](../../build/emvd-analysis/04_Singer3_Mid_clean-growl.wav) |

## Measurings, expressly no listening judgment

The audio output has been attempted, but the session does not support for the
Assistants perceptible audio input. Therefore, no claim was made about
Naturalness, style or artifacts. Cubase Pro 16 was only available for accessibility
All processing was done offline, without any changes to the DAW project.

- All eight selected originals: 48 kHz, mono, PCM24, author rating 2.
- No original samples ≥ 0,999. This includes analog override
  or already lowered clipping.
- The original volume is between −34.5 and −16.0 LUFS; an unpredictable
  Comparison would be strongly influenced by the recording level.
- In the exported excerpts −23 LUFS is available after re-reading on
  less than 0,05 LU accurately confirmed. The highest with four-fold oversampling
  The estimated True Peak is −9.26 dBTP; there is plenty of control reserve.
- The spectrograms under consideration show in Clean narrow, continuous
  Harmonic, in Death Growl wider and less regular structures.
- The median of normalized autocorrelation in the clean sections is
  0,971–0,985, in the Growl sections 0,412–0,653. Method: 80 ms window,
  10 ms increments, signal band 50-1500 Hz. These values are method-dependent
  Periodicity measures, not a naturalness scale.
- The ACF frequency candidates at Growl are ambiguous and can resonate
  or sub-periods. No reliable proof of the same melody note
  or a fixed 1:2-/1:3 coupling. Same register labels are not pitch pairs.

## Consequence for the sound goal

Johann’s listening judgment: The Growls are too extreme; the melodic voice should
be preserved. The four EMVD pairs are therefore not positive sound goals,
They document the extreme direction that goes too far.

Next, compare Creaking, Distortion, Rattle and melodic CVT growl.
The [CVT selection](cvt/README.md) is prepared; the audio files are still missing
locally. Before further DSP changes, a reference with a clearly obtained melody note
And then you choose the voice-in-voice roughness.

## Reproduced

```powershell
python -m venv .venv-research
.venv-research\Scripts\python.exe -m pip install -r research/requirements-analysis.txt
.venv-research\Scripts\python.exe research/extract_emvd.py
.venv-research\Scripts\python.exe research/analyze_emvd.py
```

`analysis.json` contains original checksums, parameters, levels, spectral band components,
Periodicity Candidates and Packet Versions. `timeline.csv` contains the exact
Original and comparison dates. file format, finite samples, length,
Control and volume balance are checked in the renderer. No DSP code
has been changed; therefore no new VST3/CTest decreases claimed.

Source: Modan Tailleur, Julien Pinquier, Laurent Millot, Corsin Vogel and
Mathieu Lagrange, [EMVD 1.0](https://zenodo.org/records/8406322),
DOI 10.5281/zenodo.8406322, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Changes in audiocopies are documented above. No approval by the
The author implies.
