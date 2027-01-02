# Voice-driven Auto for Rasp and Growl

**Recommendation for Whisky and Cigars 0.9.9** — Keep the early Growl and later Rasp as a starting contour. Let a singer ask for a second accent by leaning into a connected vowel. Leave room for soft, sustained grain without a roll. The experiment below measures the existing live controls and tests one additional cue offline. It leaves the plug-in unchanged.

## How singers place roughness

| Performance evidence | Design implication |
|---|---|
| In [Suryati’s pop case study, pp. 172–173](https://journal.isi.ac.id/index.php/resital/article/download/7934/3259#page=6), a singer places growls on selected opening words, two separate words within one line and recurring words on a repeat. The study also describes legato singing across registers. | A phrase can contain several points of emphasis. A breath is one way of starting an accent. A renewed push within a connected line is another. |
| [Tilo Hähnel, Charley Patton, §4](https://www.hfm-weimar.de/popvoices/media/patton_charley/patton_charley.pdf#page=5) describes persistent fine pitch irregularity and additional subharmonics on a particular syllable as Patton raises his voice. | Allow light background Rasp with a much more selective low pulse. Subharmonics alone cannot identify a singing technique. |
| [Kate Heidemann, §3.8, examples 4 and 6](https://www.mtosmt.org/issues/mto.16.22.1/mto.16.22.1.heidemann.html) describes both harsh accents and quieter hoarseness in Otis Redding’s *These Arms of Mine*. | A reliable soft vowel can carry Rasp. Absolute input level is a poor selector for the two textures. |
| [VoxTape’s teaching example](https://voxtapestudios.com/post/Distortion-101-The-Healthy-Way-To-Add-Grit) contrasts a short growl at the start of selected notes with a lighter sustained rasp. | Use this as a default contour for a strong onset. A soft entrance can stay clear. |
| [Tobias Marx on Fats Waller, pp. 2–4](https://www.hfm-weimar.de/popvoices/media/waller_fats/waller_fats.pdf#page=3) links occasional roughness to stressed syllables high in Waller’s own modal register and describes more continuous roughness late in songs. [James LaBrie’s interview about *Awake*](https://www.dtnorway.com/en/through-my-words/2021/breaking-absolutes-yt-channel-2021-james-labrie-interview/) describes gritty verses and clean choruses in *Caught in a Web*. | Use register only relative to the singer and as supporting evidence. Let the musician direct section contrasts with host automation. |

These are individual examples and teaching descriptions. Rasp and Growl here name the plug-in’s textures. The studies do not establish a universal timing law, a physiological mapping to the controls or a way to infer lyrical intent from audio.

## What the current controls can express

[WhiskyAndCigarsDSP.h](../src/WhiskyAndCigarsDSP.h) derives a shared gate from dry tracking, local periodicity, onset and level. [Motion.h](../src/dsp/Motion.h) bridges gaps up to 55 ms. Both Auto gains depend on elapsed voiced time, the same short-term drive and the gate. At full Auto, once elapsed time reaches one second, their targets reduce to

```text
activeRasp  = raspKnob  × gate × drive × 0.750
activeGrowl = growlKnob × gate × drive × 0.482
```

With equal nonzero knobs and an open gate with nonzero drive, the control ratio settles at **1.556**. A later crescendo can raise both gains together. It cannot independently bring the Growl control forward. The synthesis still responds to pitch, pressure and vowel colour. Meter ratios do not measure perceived loudness or wet signal energy.

The [hand gestures](motion_accents.py) illustrate why that matters. On the Ah, the intended peaks move from 0.88 Rasp / 0.12 Growl to 0.26 / 0.81. The live meters average 0.663 / 0.475 during 0.68–1.13 s and 0.674 / 0.433 during 1.60–1.93 s. These are different renderers and the hand curve is one artistic option. The [earlier listening notes](PHRASE_MOTION.md) favour a single gesture here. Forcing the late roll on an unchanged Ah would defeat that goal.

## A causal test for renewed emphasis

The [C++ probe](auto_meters.cpp) runs the Windows x64 source DSP twice on each dry mono take at 48 kHz. Both runs use Rasp and Growl at 100%, all other textures off. Auto is 0% for the common gate estimate and 100% for the two active controls. The [analysis](auto_accents.py) uses completed 1 ms frames of input power and the fixed meter. No future note length is available. The [offline phrase model](phrase_motion.py) can use that length and the next vowel.

1. Require at least 450 ms with the fixed meter at or above 0.5. This isolates held sounds for the experiment.
2. Smooth input power with 35 ms and 350 ms time constants. Compare the short level in dB against both the long level and the short level 150 ms ago.
3. Mark a candidate after exceeding **both** references by the threshold for 30 consecutive ms. Allow one mark per crossing and at least 400 ms between marks.

On a copy of the project Ah, ramp gain linearly in dB from 1.15 to 1.30 s, hold to 1.65 s and return to unity by 1.85 s. This isolates amplitude and does not simulate changes of vocal effort or vowel shape.

| Ah input | Current mean Rasp / Growl at 1.30–1.45 s | First candidate at 3.5 dB |
|---|---|---|
| Original vibrato | 0.662 / 0.426 | None |
| +3 dB swell | 0.692 / 0.445 | None |
| +6 dB swell | 0.707 / 0.455 | 1.307 s |
| +9 dB swell | 0.716 / 0.460 | 1.284 s |

Scaling the original and the +9 dB case to one quarter amplitude preserved their decisions. The +9 dB case took 134 ms from the beginning of the ramp to detection. That is a response time for this input. The probe adds no delay to the plug-in.

Across the nine unmodified takes, thresholds of 2, 3.5 and 5 dB yielded **17, 7 and 4** candidates respectively. At 3.5 dB the listening locations in seconds are **high18** 5.507 and 10.338, **high24** 1.546 and 6.027, **high8** 11.050 and 16.142, and **mid20** 7.080. There are no confirmed labels for these events. The detector also finds nothing on the gradual rise of EMVD 3 High around 11 s at this setting. A single level threshold would miss that musical opportunity. A fader ride can also imitate a vocal swell.

## Mapping to audition next

- **Onset.** Keep the existing consonant and confidence gate. For an assertive voiced entry, peak Growl early and let it recede over roughly 150–300 ms. Scale entry strength against recent voiced levels. Start conservatively when there is no history.
- **Sustain.** Let Rasp follow a slower level contour, including a small floor on reliable quiet vowels. Preserve the existing gradual handover. During a real decay, ease the roll out first. Keep pitch vibrato and fast runs from repeatedly restarting the contour.
- **Renewed emphasis.** Test the 3.5 dB cue as a short, smooth increase of Growl within its knob ceiling. Keep Rasp independent. For a slower swell, compare a second version that also looks for a sustained change in relative upper-band energy or a settled pitch change following a level dip. Vowels themselves change spectral balance. Require corroboration and compare against simple gain rides. [Toh, Zhang and Wang](https://www.comp.nus.edu.sg/~wangye/papers/1.Audio_and_Music_Analysis_and_Retrieval/2008_Multiple-Feature_Fusion_based_Onset_Detection_for_Solo_Singing_Voice.pdf) discuss why pitch glides make solo singing onsets ambiguous. Onset detection and musical emphasis are distinct tasks.
- **Implementation boundary.** Give the accent its own state. Resetting the shared age would also affect Creaking and Rattle. Keep the existing Auto interpolation, zeroed branches, automation, latency and legacy path. Precompute coefficients and reserve history in `prepare`. Update bounded state from dry audio only.

Start with a level-matched blind comparison of the current build, the level cue and the combined cue. Include the seven timestamps, the unmodified Ah, EMVD 3 High at 10.5–13.9 s, the soft voice and unused phrases. Mark misplaced accents, clear endings, intelligibility and whether the roll stays inside the sung note. For any live DSP change run native CTest and VST3 signal tests, checking melody and secondary pulsation separately. This control study includes no listening judgment or host validation.

## Reproduce

From the repository root with the [local takes](PHRASE_MOTION.md#reproduction), [research dependencies](requirements-analysis.txt) and an x64 Visual Studio developer shell, run

```powershell
New-Item -ItemType Directory -Force build/auto-study | Out-Null
cl /nologo /O2 /EHsc /std:c++17 /Isrc /Fo:build\auto-study\auto_meters.obj /Fe:build\auto-study\auto_meters.exe research\auto_meters.cpp
.\.venv-research\Scripts\python.exe research/auto_accents.py build/auto-study/auto_meters.exe
```

The probe is standalone C++17. On macOS build it with `c++ -O2 -std=c++17 -Isrc research/auto_meters.cpp -o build/auto_meters` and pass that path to the Python script. Only the Windows x64 run is reported here. No vocal files are distributed with this study.
