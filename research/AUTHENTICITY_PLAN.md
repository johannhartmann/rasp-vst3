# Can the singer plausibly be making this sound?

Start from Whisky and Cigars 0.9.10 at `7f559a4`. The [previous scores](../docs/voice-lab.md#0910-listening-notes) average five criteria at moderate settings. Retire that average as the target for sound design. Judge each texture by its audible resemblance to a singer performing the intended effect. Record melody, intelligibility, placement and technical defects separately.

## 1. Freeze a fair comparison

- Save the 0.9.10 bundle, module hash, dry input hashes, parameter events and matched renders locally before rebuilding. Keep the 0.9.9 reference available. Use a fixed test host, compensate latency and match whole phrases to −23 LUFS or the same lower level for headroom.
- Use the held Ah, low9, mid14, high22, soft and freestyle for development. Include entrances, connected vowels, repeated emphasis without a breath, vibrato, strong consonants and fading endings. Use Reeve and Sophie for repeatable regression checks. Base authenticity decisions on human singing.
- Reserve at least six additional singers, two per register, before tuning. Exclude singers used in earlier development and listening rounds. Keep every take from a given singer in one group. If there are too few fresh singers, report the reused material separately. Keep recordings, trial keys and render files private.
- Use the [CVT examples](references/cvt/ANALYSIS.md) as listening anchors. Distortion is only a proxy for Rasp. The examples lack paired clean takes. For a stronger check, use locally authorized dry and naturally rough performances of the same line by the same singer when available. Exclude extreme death growls from the melodic target.

## 2. First experiment — separate sound from phrasing

Start with Growl on a held low note, a high sustained vowel and a connected line with a second push. Repeat with Rasp. Mute the other three textures. Render each row through the same VST3 and keep the same input and control ceiling.

| Render | Automation | Question |
| --- | --- | --- |
| Dry | All textures off | Which irregularities were already present? |
| Fixed | Auto off, constant depth | Does the sound break down even on one vowel? |
| Hand-shaped | Auto off, draw a curve from the dry performance | Can a well-placed accent sound convincing with the existing engine? |
| Current Auto | Full Auto, same maximum depth | Does automatic placement lose anything the hand curve gets right? |

Use the [existing gestures](motion_accents.py) as starting points. Mark likely accents and places that should stay clear on the dry track before hearing the results. Compare the same accented syllable at similar perceived roughness as well as the entire phrase. Save one failure timestamp and a description for every rejected take.

If even the hand-shaped vowel sounds electronic, work on synthesis first. If the vowel works but the automatic phrase fails, change Auto first. If a render wins by making the effect hard to hear, repeat at equal perceived strength. Keep the better component fixed during each experiment.

## 3. Test one change at a time

| Priority | Candidate | Reject it if |
| --- | --- | --- |
| Growl | Compare the current grouped pulse with a variant whose low motion follows closure energy and relaxes on releases. Separately test less periodic locking on long notes. | A second pitch, steady motor sound or regular tremolo emerges, or the roll disappears on high notes. |
| Rasp | Compare the current grain with phase-aligned changes to existing harmonics. Then vary closure sharpness with vowel and effort. | The difference is mainly extra brightness, continuous fizz, hollow vowels or rough consonants. |
| Auto | Compare the current contour, the [3.5 dB cue](AUTO_ACCENTS.md) and a version requiring additional vocal evidence. Give Growl its own short accent and recovery. Let Rasp sustain independently. | A gain ride, vibrato, sibilant or quick run repeatedly triggers Growl, or a connected second accent remains impossible. |
| Rattle | Compare variable contact timing alone with the two resonances enabled. Check Melodic and Striking separately. | Long notes reveal a regular flutter, a whistle or a second note. |
| Creaking | Compare short groups of closures with and without the change in spectral tilt. Listen to both sides of the accent. | The same tick appears on every syllable or the effect runs through a steady vowel. |

At full Auto the current Rasp/Growl gain ratio settles near 1.556 after one voiced second with equal knobs and nonzero drive and gate. This is a control limitation. It says nothing about the solo timbre with Auto off. Check the seven candidate accents in the Auto study, its missed slow swell and the gain-ramped Ah. The seven locations are unlabelled. Count false triggers and missed accents against listening annotations, separately.

## 4. Decide before seeing the version labels

1. In the [voice lab](../docs/voice-lab.md), add a randomized comparison that hides version names, meters and waveforms until votes are saved. Allow replay and ties. Include identical pairs and hidden repeats to check consistency. Save the order and reveal key separately.
2. Compare 0.9.10 and each candidate at 50%, 75% and 100% with Auto off. Also compare at matched perceived roughness. Use 100% as a stress test and report its failures. Check Auto separately at 0%, 50% and 100%, then combine the winning variants at realistic mix levels.
3. Log singer, phrase, knob, depth, audible effect identity, strength, authenticity, preferred version or tie, defect and time. A missing or misidentified effect fails the trial. A 7 means plausible in a mix with an audible giveaway in solo. A 9 means clearly audible and convincing in solo throughout the phrase. A 10 means no audible giveaway on repeated listening.
4. Proposed acceptance rule per texture: median authenticity at least 9 at **both** 50% and 75% on held-out human singers, with no register median below 8. Report scores by singer, ties and failures. Require more wins than losses against 0.9.10 at matched strength. Score both Rattle characters separately. Never let a clean technical test compensate for a weak sound.
5. Keep one-listener results provisional. Seek independent ratings from a singer familiar with rough techniques and a recording engineer before making a broader claim. Once a test take guides tuning it becomes development material. Use fresh takes for the next final comparison.

## 5. Integrate and verify

Promote only changes that pass their own comparison. Retest all four solo controls and combinations after changing shared state. Preserve automation IDs, range, mono layout, legacy playback, dry null and latency. Keep the audio thread bounded and allocation-free.

Run native CTest, VST3 signal tests at 44.1, 48 and 96 kHz, the hot-input sweep, abrupt automation and variable blocks. Check pitch flags against the recording and harmonic peaks, especially near the tracker ceiling. Verify the validator, ASIO at 64 and 128 samples, and a final Cubase insert and export. Record the exact build, settings, test scope and remaining failures with each decision.
