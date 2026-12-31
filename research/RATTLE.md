# Rattle on sung vowels

Run both [reference renderers](PHRASE_MOTION.md#reproduction) and compare `melodic.wav` and `bold.wav` in each take directory. The latter corresponds to Striking. The comparison uses full takes at −26 LUFS. Measurements and checksums are in `build/phrase-motion/rattle.json`.

**The earlier listening test favored Melodic.** On the long final note of EMVD 3 High, the vowel remains recognizable as the roll opens into individual rough accents. Bold gives the pulses more weight. The Ah still sounds nasal in places. The treatment is subtle on quiet or short notes. The more extreme CVT examples have a different character.

## Design

In the male CVT rattle, several upper-mid accents occur about 0.2 s apart from 2.7 s onward. One analysis window also shows fast modulation around 71–80 Hz. In the female recording, the rough passage has strong components near 3.3 kHz and later near 1.5 kHz. The earlier Groups version mainly emphasized energy below 1.4 kHz in the high EMVD ending. These different voices and vowels suggested testing two time scales and moving resonances. They cannot establish the physiology.

Early versions added a nasal “ha” to closed vowels. The [offline processor](rattle_motion.py) adapts resonance to existing harmonics. All audio comes from the singer. Irregular motion near 73 Hz enters first. Groups near 5–9 Hz develop on sustained vowels as resonances move. Strong low partials reduce the effect. The shared accent envelope comes from the [phrase model](phrase_motion.py).

## Listening cues

Compare EMVD 3 High from 9.65 s, EMVD 11 Mid from 0.05 s and the soft voice from 2.62 s. Check that the melody stays clear as individual pulses become audible.

Agreement with the dry pitch tracker within 50 cents ranged from 91.5–100% for Melodic and 87.8–100% for Bold. Protecting low partials improved the Ah from 64.1% to 94.2% for Melodic. Use these measurements to flag possible pitch changes.
