# Offline vocal experiments · Rasp, growl, rattle and pitched creaking

The two renderers take a single dry vocal. The focused comparison follows the changes to rattle and creaking. The full comparison also includes rasp, growl, a combined phrase model, distortion and diagnostic controls. The baseline is [throat-riot at 4d936c8](https://github.com/johannhartmann/throat-riot/tree/4d936c8b85393b4abeffb0931939aefc53370f14). The live plug-in is unchanged.

## Quick start

Run from the repository root with Python 3.12 and FFmpeg on PATH. The tests and the example below use the committed vowel and require no reference downloads. Use a fresh output directory for each run.

```bash
python3 -m venv .venv-contacts
source .venv-contacts/bin/activate
python3 -m pip install -r research/physical/requirements.txt
export OPENBLAS_NUM_THREADS=1
python3 -m unittest discover -s research/physical -v
python3 research/physical/render_contacts.py --output build/ah examples/input/ahh.wav
```

Open `build/ah/throat-riot-Rattle-Creaking.html`. Substitute your own vocal or pass several paths to compare different performances. For just the new effects and dry vocal, use `--new-only`. The two independent depth flags are `--rattle` and `--creak`, ranging from 0 to 1. `--automation research/physical/contact-automation.csv` demonstrates time in seconds and linear depth changes for both effects.

## Reproduce both listening studies

The optional preparation step downloads five CC0 previews to `build/physical-inputs` and verifies SHA-256 hashes. It reuses the tracked Ah. For cached MP3 previews named by ID, use `--from-dir /path/to/cache` instead of `--fetch`. Renderers only use local files. The first comparison needs Python and FFmpeg. For the 23-version comparison also use Linux or WSL with a C++17 compiler such as g++ to build the temporary core variants. The command that runs `phrase_reel.py` expects the six reference takes.

```bash
python3 research/physical/prepare_inputs.py --fetch
python3 research/physical/render_contacts.py --workers 3 --output build/contact-comparison
sha256sum -c research/physical/upstream.sha256
python3 research/physical/render_physical.py --output build/physical
python3 research/physical/phrase_reel.py build/physical
```

Each comparison writes its own self-contained HTML player and aligned FLAC files. The focused renderer also produces `throat-riot-Rattle-Creaking-AB.wav` when run on the reference set. The wider study produces `throat-riot-Listening-Lab.html` and the reel script adds `throat-riot-Phrase-AB.wav`. Keep all generated audio, player exports and measurements under the ignored build directory. The scripts import Python baselines from the current checkout. Use `--repo` only with a trusted alternative checkout.

## Full study and integration points

- [physical_motion.py](physical_motion.py) estimates pulse locations from a pitch clock steered toward peaks in the LPC residual. Compare attenuation alone with flank reshaping and upper harmonic redistribution. Growl uses an independent phase with adjustable free rate and coupling, including an uncoupled control. A separate gesture can release before voicing ends. Resonance changes shift and damp estimated vowel poles.
- [render_physical.py](render_physical.py) exposes independent `--rasp` and `--growl` controls plus `--intensity`, `--free-hz`, `--lock-hz` and `--tract`. Its [automation example](automation-example.csv) has seconds, overall expression, rasp and growl. The combined model blends rasp and growl. Rattle and pitched creaking are separate renders.
- [contact_motion.py](contact_motion.py) provides the updated rattle and creaking audio in both studies. Call `render_contacts(samples, ContactSettings(...))` with a finite mono array at 48 kHz of at least 0.5 seconds. It returns unnormalized audio keyed by `rattle` and `creak`, a control trace and closure data. At zero depth the corresponding raw output is dry. The CLI applies listening gain after processing.
- [physical_baselines.py](physical_baselines.py) reproduces the repository's Python comparisons and compiles temporary copies of the 0.2.0 C++ core with latency compensation. The wider lab includes removal of timing displacement, the separate growl pulse and half-rate motion. The previous offline contact algorithms remain in `physical_motion.py` for direct A/B comparison.
- A real-time port will need replacements for whole-take statistics, forward and reverse filters, pitch analysis and look-ahead release. The offline implementation allocates arrays and uses future frames. Keep it outside the plug-in audio callback.

## Listen

Open the focused comparison player in a browser. Select the singer at the top. Space plays, D gives the dry voice, A and B switch the render while playback continues, and L toggles looping. The two main presets use **A for the previous offline experiment** and **B for the revision**. The Original presets use the repository's Python renders for A. The fifth preset compares the two new sounds directly.

All six takes are complete. To compare in a DAW, drag files from the same source folder under the output directory to the same start position on mono tracks. Use unity gain, no additional normalization and exclusive solo.

| File stem | Version |
|---|---|
| dry | Unprocessed performance, loudness matched |
| old_rattle and old_creak | Previous physical experiments, formerly new_rattle and new_creak |
| rattle and creak | Revised effects, default depth |
| rattle_melodic and phrase_creak | Repository melodic Rattle and phrase Creak at its original 0.73 depth |

The separate 70-second WAV starts with two phrase comparisons. The closing glide provides a direct comparison of the two effects with a common dry reference.

| Passage | Previous A | Revised B |
|---|---|---|
| Rattle on the final calls of Climbing phrases | 0:00 | 0:08 |
| Creaking on the first lines of Freestyle vocal | 0:16 | 0:25 |
| Creaking on the reference Ah | 0:34 | 0:37 |
| Rattle on the reference Ah | 0:40 | 0:43 |
| Complete hummed glide | Dry at 0:46 | Rattle at 0:54 and creaking at 1:02 |

## What changed

**Creaking.** The previous algorithm weakened alternating pulses throughout a voiced region. On Ah this produced a persistent two-cycle pattern. The new one works on the LPC residual, changing pulse width, strength and spacing together. A delayed closure pays back the timing difference by the next group boundary. Short motifs of two to five pulses alternate with single recovery pulses. Some weak-to-strong transitions briefly tighten and release. A separate gesture emphasizes the beginning and end of vowels while retaining activity inside quiet notes. The target is a pitched, uneven catch. Sustained vocal fry is outside the target.

**Rattle.** The target is a grouped arytenoid-style rattle over a melodic voice. Two moving phases drive one variable opening. A contact can miss entirely. A deeper closure lasts longer, and its opening and closing edges excite different short responses through the singer's changing vowel filter. A slower motion groups those contacts and emphasizes existing upper resonances. The weak phase pull fades out around a two-to-one frequency ratio. This helps keep the effect distinct from regular creaking on low notes.

**Protecting the note.** On the added signal, the renderer compares repetition after one dry cycle with repetition after two, three and four cycles. If the larger period is unusually strong, it reduces that part of the change locally. Other safeguards use dry voicing, remaining vowel duration and the singer's existing high-frequency energy. The dry waveform stays on an aligned path. No pitch shifting, note quantization, audio oscillators or independent noise layer are used. These are working sound-design models. The internal aperture, phase and pulse traces are estimates, and the takes have no matching naturally rough performances for perceptual validation.

## Checks on the six performances

Pitch agreement counts the dry voiced frames in which the processed autocorrelation pitch lies within 50 cents of the dry estimate. Only dry frames with strength above 0.70 count. Missing processed pitch counts as disagreement. Praat was run with 5 ms spacing and a 68–820 Hz search. The tracker can latch onto real subharmonics. Its reading does not dictate what a listener hears.

| Complete take | Previous creak | Revised creak | Previous rattle | Revised rattle |
|---|---:|---:|---:|---:|
| Climbing phrases | 69.90% | 98.46% | 91.88% | 97.22% |
| Freestyle vocal | 58.44% | 99.14% | 96.42% | 98.41% |
| Scat and short notes | 85.35% | 97.74% | 99.79% | 98.21% |
| Soft melody | 83.47% | 97.34% | 99.82% | 98.67% |
| Hummed glide | 99.92% | 98.47% | 99.83% | 98.98% |
| Original Ah | 1.84% | 100.00% | 100.00% | 100.00% |

For creaking, the longest uninterrupted octave-low estimate on Ah fell from 2,405 ms to zero. On scat it fell from 945 to 55 ms. There are small declines in agreement on some takes, particularly rattle on short notes. Listen for extra grain on the soft vocal and for the distinction between the effects getting less clear during rapid articulation.

The change also remains measurable in the sound. For rattle, the 4–13 Hz component of the upper vocal envelope increased on all six takes. On Ah it rose from 15.1% to 25.2% of the envelope RMS. For creaking, the RMS of the added signal relative to the dry track increased on all six takes. This checks that the pitch gains did not come from fading the effect away. These measurements do not measure authenticity.

The masters are 24-bit, 48 kHz mono FLAC. All 42 versions and the browser's decoded 16-bit copies measured between −28.02 and −27.98 LUFS integrated, with highest true peak −3.26 dBTP. Each received a constant gain independently. The WAV uses 8 ms outer fades per excerpt and re-matches each excerpt. FFmpeg supplies input measurements only. No additional limiter is applied. The web player uses a 16 ms crossfade and a 3 ms edge taper for playback.

The aggregate measurements.json includes hashes, pre-match difference levels, octave-run lengths and two envelope measures. The latter are RMS ratios of the 4–13 Hz and 40–110 Hz components of the Hilbert envelope in the 1.2–4 kHz vocal band to the total envelope, on frames where the shared focus exceeds 0.7. Each source folder also contains controls.csv at 2 kHz and closures.csv at the estimated closure times. Time is in seconds, rate and other_rate in Hz. In the closure table, shift is in 24 kHz samples, group identifies the initial mark of the motif, and pulse_gain is the signed control before scaling. Ignore inferred events under a closed gate.

## Recording credits

The first five are decoded from complete Freesound HQ preview files, so they retain some compression artifacts. The last is the original repository vowel. All are [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Direct provenance also appears in sources.json.

| Folder | Singer and recording |
|---|---|
| rise | [dmyra · 634436](https://freesound.org/people/dmyra/sounds/634436/) |
| freestyle | [buggly · 697384](https://freesound.org/people/buggly/sounds/697384/) |
| scat | [se2001 · 464239](https://freesound.org/people/se2001/sounds/464239/) |
| soft | [buggly · 752368](https://freesound.org/people/buggly/sounds/752368/) |
| glide | [owstu · 727705](https://freesound.org/people/owstu/sounds/727705/) |
| ah | [hy96 · 48171](https://freesound.org/people/hy96/sounds/48171/) |
