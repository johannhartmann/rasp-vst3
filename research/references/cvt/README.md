# Next round of reference: melodic voice with roughness

Johann’s decision: The EMVD growls are too extreme. The sung melody
must be clearly preserved. Creaking, distortion, rattle and melodic growl
are compared as separate candidates; no final control structure yet.

The following numbers and designations are from the CVT source pages.
All eight audios were provided locally by the user. The original MP3s are
in this folder; they were not heard by the assistant.
“Melodic Growl” is our selection criterion, not a confirmed finding about
It's an unheard of recording.

| Candidate | Source | Male example | Feminine example |
| --- | --- | --- | --- |
| Creaking in a Vocal Phrase | [Creaking, #240](https://cvtresearch.com/description-and-sound-of-creak-creaking/) | [CVT M 240.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+240.mp3) | [CVT F 240.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+240.mp3) |
| Distortion in Curbing | [Distortion, #219](https://cvtresearch.com/effects/distortion/) | [CVT M 219.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+219.mp3) | [CVT F 219.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+219.mp3) |
| Rattle in a vocal phrase | [Rattle, #245](https://cvtresearch.com/description-and-sound-of-rattle/) | [CVT M 245.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+245.mp3) | [CVT F 245.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+245.mp3) |
| Growl in Curbing | [Growl, #255](https://cvtresearch.com/description-and-sound-of-growl/) | [CVT M 255.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+M+255.mp3) | [CVT F 255.mp3](https://s3.eu-central-1.amazonaws.com/cvtsoundlibrary/files/CVT+F+255.mp3) |

Publicly accessible audio samples are not CC0 releases. The originals and
Audiocopies remain outside of version management.
Source: Complete Vocal Institute / CVT Research.

## Prepared auditory comparison

[Acoustic analysis and next DSP attempts](ANALYSIS.md) ·
[Analytical view](../../../build/cvt-analysis/index.html) ·
[Measurements with source checksums](analysis_metrics.json)

[Listening page with eight players](../../../build/cvt-comparison/index.html) ·
[Measurements and time stamps](../../../build/cvt-comparison/README.md) ·
[Provenance and checksum](comparison_manifest.json)

All eight complete recordings are with constant gain on −23 LUFS
Adjusted: 44.1 kHz, stereo, PCM24. No cuts, compression or
change in pitch. Two runs each contain the male or male enemae.
female examples in order A Creaking, B Distortion, C Rattle,
D Growl; four other files compare M and F of a technique each.
Between examples there is 0.8 seconds of silence.

The exports have been re-read: loudness, sample number, format,
Quantization and section identity checked; original checksums unchanged.
The female rattle MP3 has peaks just above 0 dBFS when float decoding;
The audio copy has enough headroom. This alone does not lead to a clipping finding.
The same integrated loudness does not guarantee the same loud individual syllables.

Reproduction from the project strain with the packages
`research/requirements-analysis.txt`: `python research/prepare_cvt.py`.

## Listenings

1. Test recording, duration, format, level and usable vocal passages. Introductions
   or not to classify spoken explanations as a vocal reference.
2. Full short phrases received; no blanket cut-out
   If this causes the melody progression or effect insert to be lost.
3. Adapt separate audio copies with constant gain, without compression,
   Pitch correction or noise removal. Keep the originals unchanged.
4. Judge by example: Does the melody remain clear? Is the roughness part of the
   Tone? Does your strength fit? Is a rough accent or a consistently rough tone
   Wished? Which sound category corresponds to our Rasp target?
5. Different phrases and possible different people not as
   Treat controlled before/after pairs. The spectra support the
   Listening comparison, but do not prove a physiological origin.

An audio listening capability of the assistant was not in the previous session
available. As long as this remains the case, listening judgments come from the user; the local
Analysis provides measurements, time stamps and comparable leveled files.
