# Listening experiment 0.9.11

**Keep 0.9.10 as the default.** The new candidate did not meet the [authenticity target](AUTHENTICITY_PLAN.md). None of the ten texture and depth combinations reached a raw median of 9. The listener could not identify the textures reliably enough to rank them. The 0.9.10 composite scores do not establish that it meets this target either.

## Test conditions

One assistant listener heard the same dry excerpt followed by two hidden renders. Votes were saved before looking at the order. The first 3.45 seconds were used for all six singers. Processing ran in the Windows x64 VST3 host at 48 kHz, 128 frames, 96 samples of compensated latency. Whole phrases were level matched to −23 LUFS or lower for headroom. The private page plays 24-bit WAVs. The assistant heard 24 kHz mono previews. Auto was off and the four control positions were isolated, with both Rattle characters tested separately. The CVT clips were familiar listening anchors, with Distortion as a proxy for Rasp. The lyrics, registers, singers and microphones differ between CVT and the clean inputs.

| Module | SHA-256 |
| --- | --- |
| 0.9.10 | `5eb1412567a19eefdbd59ef5e07ba8f346e5cd09aff56c22d6af032c61f8d93a` |
| 0.9.11 | `96411c94b321176e049673e08fa3612d863b8b7657dfe786eca0eaf998e7d0ff` |

## What the votes support

Of 60 unique pairs, 0.9.11 won 9 and lost 17, with 34 ties. All 34 pairs judged equally intense were ties. A louder or more obvious effect may influence a vote. There was no demonstrated advantage at matched perceived intensity. The first group of four singers reserved for this experiment gave 8 wins, 14 losses and 18 ties. Two singers reused from earlier work gave 1 win, 3 losses and 16 ties.

The listener named the intended texture on 11 of 60 pairs. Five of six identical pairs got a tie. On six hidden repeats the listener repeated the preference three times and the texture label zero times. These controls undermine the reliability of the scores. Each pair received one label and two raw solo ratings. Missing or mistaken labels fail the protocol even when a score looks good.

| Texture | Depth | 0.9.10 median | 0.9.11 median | Identified | 0.9.11 by singer |
| --- | ---: | ---: | ---: | ---: | --- |
| Rasp | 50 | 7 | 7 | 2/6 | 6 7 7 7 7 8 |
| Rasp | 75 | 7.5 | 7 | 3/6 | 7 7 7 7 7 7 |
| Growl | 50 | 7 | 6.5 | 1/6 | 6 7 6 6 8 7 |
| Growl | 75 | 7 | 7 | 1/6 | 7 7 7 7 7 6 |
| Creaking | 50 | 7 | 7 | 1/6 | 5 7 7 7 7 7 |
| Creaking | 75 | 7 | 7 | 1/6 | 7 8 7 7 7 8 |
| Melodic Rattle | 50 | 7 | 7 | 0/6 | 5 7 7 7 7 7 |
| Melodic Rattle | 75 | 7 | 7 | 0/6 | 7 7 7 5 8 8 |
| Striking Rattle | 50 | 7 | 7 | 2/6 | 7 7 7 7 8 7 |
| Striking Rattle | 75 | 7 | 7 | 0/6 | 7 7 7 7 8 7 |

Singer order is EMVD 1 low, 6 mid, 16 mid, 19 high, 26 high, 27 low. Singers 16 and 19 were reused. The other four were reserved before this round. Earlier exposure cannot be ruled out. All six are now development material.

## Changes tried

- Tying Growl rebound to measured closure energy and varying the group length kept the Ah melody clearer than a stronger low pulse. On connected lines the low movement was still easy to confuse with Rattle.
- Changing upper harmonics without shifting the Rasp carrier made a dark vowel easier to hear. On some high vowels the added brightness was more obvious than the grain.
- Creaking briefly darkened the vowel and delayed individual closures. Its accents were easy to miss at moderate settings. Rattle moved energy from the low beat into upper resonances. The Melodic character was particularly hard to identify.
- Auto used a sustained rise in both power and upper-band proportion to renew Growl inside a line. The development probe rejected the gain-only Ah swell. The seven level-based candidates were unlabelled. Listening with Auto at 0, 50 and 100% on four development inputs did not establish a preference.

## Technical checks

The candidate passed both native CTest targets, 47 validator checks and the native and Pedalboard VST3 signal tests at 44.1, 48 and 96 kHz. An earlier build exceeded full scale between samples on a loud synthetic vowel. Reserving extra output headroom kept the largest 4× peak in the 18-case rerun at 0.9862.

The 200 normal and 200 hot Omnivocal renders, 20 stress cases and 32 stacked cases produced no clipped samples or flagged spikes. The 60 human candidate renders had no flagged spikes and at least 95.99% of dry voiced frames within 50 cents. Thirty additional human renders at 100% reached a minimum of 95.32%. Creaking on singer 6 caused a 270 ms octave flag starting at 20.39 s on the falling ending. The lead was still audible. The 50 and 75% versions followed the dry estimate on that ending.

A separate follow-up reduced Creaking depth on falling, higher vowels in proportion to the release envelope. On the same six singers at 100%, the longest disagreement on singer 6 fell from 270 to 20 ms, and on singer 16 from 220 to 60 ms. No singer had a longer mismatch. The level of the difference signal fell by at most 0.46 dB per phrase. Listening to all six endings left the effect subtle. This is a technical improvement on development material. The scores above apply to the unmodified candidate.

ASIO4ALL at 48 kHz ran for 30 seconds per buffer size with zero reported xruns, process overruns or callback overruns. There were four callback gaps over two blocks at 128 samples and one at 64. No new Cubase installation or export was made.

The private archive contains the 0.9.11 bundle and source patch. The restored 0.9.10 build matched the frozen renders sample for sample in all 16 voice lab cases. See the [blind trial instructions](../docs/voice-lab.md#blind-listening-with-private-human-vocals).

## Next decision

Collect independent votes on the same hidden trials before accepting a new sound. Include an experienced rough vocalist and a recording engineer. For a fresh test, pair clean and naturally rough versions of a line from the same performer, using the same recording chain and register. Check that the listener can distinguish real examples of the intended techniques without relying on lyrics. Keep the two Rattle characters separate and include an unprocessed control.
