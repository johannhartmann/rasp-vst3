# Sung roughness: researched references

Status: 30.12.2026. source codes and file metadata are checked. The EMVD has since been
provided by the user and fully unpacked; eight takes are measured
And then it is made for hearing. [Findings](EMVD_ANALYSIS.md).
The eight selected CVT audios are available locally and as
[Level-adjusted comparison](cvt/README.md) Prepared. There is no hearing of your own.
of the assistant before; audio input was not available in this session.

## Open sound target

Johann wants to test exclusively human singing and only after the
Continue working on the DSP reference selection. Rasp and Growl should be independent
be dosable. Creaking, distortion, rattle and other sung effects
remain open as additional possibilities. No final number yet
or arrangement of controllers.

“Rasp” is for the time being our listening impression, not a fixed physiological
Category The designations of different sources not unchecked
equate. In particular, assess CVT-Growl and EMVD-Death-Growl separately.

## Priority 1: Complete Vocal Institute / CVT Research

The [Research site is freely accessible](https://cvtresearch.com/why-free-of-charge/).
The institute describes recordings with trained singers,
including various techniques and transitions. On the following
Pages are the numbered examples each linked as Female and Male.

| Sound category | Concrete examples on the source page | Purpose of our hearing |
| --- | --- | --- |
| [Creak / Creaking](https://cvtresearch.com/description-and-sound-of-creak-creaking/) | #235 Creaking; #240 Creaking in a song; #234 Creaks in a song | Check slight graining during singing against short rough attacks and finishes. Candidates for the current Rasp target. |
| [Distortion](https://cvtresearch.com/effects/distortion/) | #219 in Curbing; #220 in Overdrive; #218 in Neutral without air | Compare roughness with the sung note obtained in different expressions. This means a voice technique, not a distorting plug-in. |
| [Rattle](https://cvtresearch.com/description-and-sound-of-rattle/) | #241 Arytenoid rattle; #245 Adding rattle in a song | First the isolated technique, then compare its use in a vocal phrase. |
| [Growl](https://cvtresearch.com/description-and-sound-of-growl/) | #254 in Neutral without air; #255 in Curbing; #256 in Overdrive | Compare softer and stronger sung Growl versions. |

For a first sighting: Male and Female of #235, #240, #219,
#245, #254 and #255. This results in twelve named examples and covers four
Sound categories. Which of these correspond to our goal remains a listening decision.

The pages are copyrighted by the Complete Vocal Institute.
A CC0 or general redistribution license was not found there.
Free access is not a public domain release. For original research data
refers the institute to contact; no message has been sent.

## Priority 2: Extreme Metal Vocals Dataset (EMVD)

[EMVD version 1.0, Zenodo](https://zenodo.org/records/8406322), DOI
10.5281/zenodo.8406322. The source page lists 27 singers, recordings without
Instrumental support and without subsequent effects as well as the license
**CC BY 4.0**. The categories include Clear Voice and Death Growl.
In addition to vowels held, the collection contains vocal phrases.

Suitable as a supplement for extreme growl; no equivalence with
Soul-Rasp or CVT-Growl. The [Publication](https://arxiv.org/abs/2406.17732)
expressly distinguishes the collection from lighter distortion techniques.

The [File metadata](https://zenodo.org/records/8406322/files/metadata_files.csv?download=1)
are locally as [emvd_metadata_files.csv](emvd_metadata_files.csv) stored.
They contain 1,068 lines, of which 748 with author rating 2. The general
Description mentions 760 excerpts; therefore, these details are not identical
Identify the count. Of the locally listed death growl files, 164
The highest author rating 2. Such an assessment does not replace listening.

First concrete pairs from the metadata; both files of a pair have
Author rating 2 and match in singer ID, register category and vowel:

| Singer / Register | Clean file | Growl file |
| --- | --- | --- |
| 2 / Low | Singer2_ClearVoice_Low_a.wav | Singer2_DeathGrowl_Low_a.wav |
| 2 / Mid | Singer2_ClearVoice_Mid_a.wav | Singer2_DeathGrowl_Mid_a.wav |
| 3 / Low | Singer3_ClearVoice_Low_a.wav | Singer3_DeathGrowl_Low_a.wav |
| 3/Mid | Singer3_ClearVoice_Mid_a.wav | Singer3_DeathGrowl_Mid_a.wav |

These pairs are about five seconds long. Same registry category guaranteed
Neither the same fundamental frequency nor temporal orientation. Measure both later.
The audio archive was provided by the user. Zenodo is also
[Version 1.1](https://zenodo.org/records/17813678) listed; above file selection
is consciously bound to the actually retrieved metadata of version 1.0.

## Access and next review

The references enable the targeted selection of real sung effects.
EMVD and the eight selected CVT recordings are provided locally by the user.
The existing three CC0-Clean candidates remain separate.

After provision per example audible technology, usable time windows,
Document pitch maintenance, space/codec/clipping and suitability as a reference.
Then adjust short sections in the level and select the sound targets together.
Until then, no new DSP variant can be derived from a mere source designation.
