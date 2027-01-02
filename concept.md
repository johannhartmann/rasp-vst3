# Whisky and Cigars – Implementation plan up to version 1.0

Whisky and Cigars is an open-source VST3 for dry, monophonic vocals. Rasp adds a grainy edge and Growl adds a lower rolling texture. Both are independently controllable and automatable. Preserve pitch, vowel identity and intelligibility. Creaking and Rattle provide additional accents. The release targets are a signed universal macOS package and a signed Windows bundle for Intel, AMD and Arm.

**Experimental vocal model.** The [source-model study](research/VOCAL_MODEL.md) covers issues #3–14. The [fourth pass](research/VOCAL_MODEL.md#fourth-pass-on-texture-identity) tests pulse recovery, syllable timing and grouped Rattle contacts. The [fifth pass](research/VOCAL_MODEL.md#fifth-pass-on-vowel-texture-and-short-accents) keeps the warmer Growl and Striking rate change in the offline probe for further comparisons. The [sixth pass](research/VOCAL_MODEL.md#sixth-pass-on-the-growl-pulse) tests the low and high bands of Growl together. The 24 kHz variant requires `WHISKY_AND_CIGARS_VOCAL_MODEL=ON` in a separate build directory. Keep the current sound for release builds until the blind listening results support a change.

The [phonation experiment](research/PHONATION.md) compares synchronized human measurements with the audio estimator and tests four coupled effects. Build with `WHISKY_AND_CIGARS_PHONATION=ON` in a separate directory to audition it.

The [pulse study](research/PULSE_STUDY.md) tests transparent resynthesis, pulse depth, shape and ventricular constriction. Use `WHISKY_AND_CIGARS_PULSE_BODY=ON` in a separate build to try the causal Rasp variant with the other phonation effects.

The [articulation study](research/ARTICULATION.md) tests transient Growl acceleration, Rasp relief on held vowels, spaced Creaking catches and a voiced Rattle rebound. Build with `WHISKY_AND_CIGARS_ARTICULATION=ON` for the combined experiment. Release builds keep the existing sound.

The [Rattle follow-up](research/ARTICULATION.md#pressure-and-recovery) keeps the listener's selected Rasp, Growl and Creaking. Use `WHISKY_AND_CIGARS_REBOUND=ON` in a separate build to hear pressure recovery after each contact, softer Melodic attacks and more distinct Striking pulses. Ratings are provisional. High rounded vowels and subtle effects on lyrics need further listening.

The [audio inspection workflow](docs/audio-quality.md) checks native renders for discontinuities, overloads, limiter action, automation errors and pitch changes. It includes a local listening report and known-fault calibration on singing.

**Listening experiment 0.9.11** remains separate from the default build. See the [authenticity plan](research/AUTHENTICITY_PLAN.md) and [blind listening report](research/LISTENING_011.md).

**Current source build 0.9.10** couples the four textures through a shared estimate of pressure and the vowel envelope. Growl follows the vocal cycle. Rattle changes its spacing and resonances with the voice. See the [listening comparisons](docs/voice-lab.md#0910-listening-notes).

**Pending acceptance tests** include stable live operation, Johann’s [Listening approval](WINDOWS.md#listening-comparison) and the signed platform packages. For local comparison, there are twelve vocal takes, including three other phrases outside of calibration.

[Controls](#controls) · [Sound references](#sound-references) · [Native hosts](#native-hosts) · [Acceptance](#common-acceptance-criteria)

## Controls

Use five continuous controls and a two-position switch. Give Rasp and Growl equal prominence. Host bypass has ID 7.

| Control | Type and default | Role |
|---|---|---|
| **Rasp** | Large knob, 0–100%, **35%** | Fine grain through strong roughness. |
| **Growl** | Large knob, 0–100%, **0%** | A lower roll inside the sung note. |
| **Creaking** | Small knob, 0–100%, **0%** | Brief creaks at attacks, changes of pitch and releases. |
| **Rattle** | Small knob, 0–100%, **0%** | Groups of irregular pulses on held vowels. |
| **Rattle Character** | Switch, **Melodic** or Striking | Melodic keeps the voice prominent. Striking emphasizes individual pulses. Place the switch beside Rattle. |
| **Auto** | Knob, 0–100%, **0%** | Follow phrasing, emphasizing Growl earlier and Rasp later within the selected amounts. |

**Layout** — Make Rasp and Growl the primary controls. Group Creaking, Rattle and its character switch together. The knob pointer shows the target from the user or host. An outer arc shows actual modulation.

**Interaction** — Zero disables a texture. With all four at zero the result is latency-aligned dry audio regardless of Auto and Rattle Character. Users can select the character while Rattle is off. Smooth the transition between characters. Auto leaves saved values and host automation intact. Creaking and Rattle keep independent accent detection. Preserve voicing and consonant protection.

**Other functions** — Use host bypass. Version 1.0 needs no separate on/off switches, mix, rate or distortion controls. Expose all six sound controls to automation. Preset actions and project conversion are user commands. Support keyboard entry, fine adjustment and double-click reset to each default, including 35% for Rasp.

**Legacy projects** — Show the original control with its 65% transition into Growl. Explain the sound change before converting. Switching engines is a deliberate user action outside host automation. Test small windows, high DPI, keyboard focus and disabled textures.

## Sound references

Prepare the [nine local voices](research/PHRASE_MOTION.md#reproduction) and use the [listening protocol](CONTRIBUTING.md#listening) for comparisons with the live plug-in.

| Function | Comparative material | Listening decision |
|---|---|---|
| Rasp | EMVD 11 Mid, 1–4.4 s, and the [Ah](examples/input/ahh.wav) | The edge sits in the vowel without periodic humming or an octave jump. |
| Melodic Growl | EMVD 3 High, 10.5–13.9 s | The roll starts within the note and releases before its end. [Death growls](research/references/EMVD_ANALYSIS.md) exceed the intended strength. |
| Creaking | EMVD 3 High and the [CVT references](research/references/cvt/ANALYSIS.md) | A short creak at the vowel edge leaves the next note clear. |
| Rattle | [Melodic and Striking](research/RATTLE.md) on sustained vowels | Melodic keeps the voice prominent. Striking gives individual pulses more weight. |
| Phrasing | [Manual gestures](research/motion_accents.py) and [Auto](research/AUTO_ACCENTS.md) | Preserve the start, emphasis and release of a phrase. Avoid repeated accents on vibrato and fast syllables. |

## Compatibility and real-time processing

Preserve the [plug-in identifiers](src/DistrhoPluginInfo.h), VST3 classes, parameter IDs, automation and mono buses. Verify them in the [native host](CONTRIBUTING.md#native-host-on-windows-x64). Check saved legacy states and new instances separately, including corrupt data and the shared 35% default.

1. `prepare` reserves ring buffer and filter states for the sampling rate. `reset` resets history and deterministic random states. In the audio path, effort and memory remain limited. No allocations, locks, file operations, or Python calls in `run` and `process`.
2. Delay the dry signal in full bandwidth. In parallel at the input, determine level, pitch, periodicity, envelope and vocality. Rapidly reduce the effect in the case of uncertain pitch, breath, fricatives and silence. Do not follow from the processed output.
3. Share LPC analysis and inverse filtering. Ensure stable coefficients and limited time shifts. The existing analysis around 12 kHz versus the 24 kHz analysis of the [Offline model](research/vocal_motion.py) Check for altitude loss, aliasing and CPU costs.
4. **Rasp** changes the existing excitation irregularly and emphasizes the middle and upper partials. Protect deep components. **Growl** modulates the same excitation more slowly, with a slightly pitch-dependent rate and changing depth. The rigid third coupling remains in the old mode. No additional audible bass oscillator.
5. The differences lead through the estimated formant envelope, align in time and add separately metered to the dry signal. Intercept excessive peaks in the effect portion. Zeroing of all sound controls delivers the original after latency compensation. Loudness adjustment of the audio files remains a test step outside the plug-in.

Report the actual latency through `setLatency` and check it with an impulse. The default build reports 96 samples at 48 kHz. Check dry, bypass and legacy audio after latency compensation. Measure the melody and secondary pulsation independently at high settings.

## Native hosts

| Host process | Path below `whisky-and-cigars.vst3/Contents/` | Concrete proof |
|---|---|---|
| macOS Apple Silicon | `MacOS/whisky-and-cigars` | Universal Binary contains arm64 and x86_64. ARM64 host loads the arm64 share. |
| macOS Intel | `MacOS/whisky-and-cigars` | Load the same bundle on an Intel Mac in an x86_64 host. |
| Windows x64 | `x86_64-win/whisky-and-cigars.vst3` | PE 8664, regular x64 module in the x64 host. |
| Windows ARM64 Classic | `arm64-win/whisky-and-cigars.vst3` | PE AA64, classic ARM64 module in native ARM64 host. |
| Windows 11 Arm with Cubase | `arm64ec-win/whisky-and-cigars.vst3` | Arm64EC host, module with x64 identifier and hybrid feature, actually log loaded path. |

Record the commit, toolchain, loaded module, CTest, validator, signal comparison and package hash for each architecture. Identify missing native tests. See [platform checks](.github/workflows/platform.yml), [build notes](research/OPEN_SOURCE_BUILDS.md) and [Windows host testing](WINDOWS.md). The Cubase shutdown hang seen with 0.2.0 remains unexplained. Repeat the [release order checks](CONTRIBUTING.md#release-order) when investigating unloading.

## Release

Follow the [release process](RELEASE.md) for signing, notarization and distribution. Test the final downloads on each target. Verify installation, update from 0.2.0, scan, insert, preset selection, automation, save, reopen, export, removal and rollback. Compare saved bounces with the editor open and closed. Record the OS, host version, process architecture, module path and any outstanding findings.

## Common acceptance criteria

For each DSP change, run the native CTest and signal tests through the built VST3 on the available target hosts. For publication, all promised goals must be checked. A missing test shall be openly identified in the report.

| Verification | Existence criterion |
|---|---|
| Sampling rate and block size | 44.1 / 48 / 96 kHz, fixed and changing blocks including 32, 127 and 1024 samples. With the same control and the same starting state, maximum absolute difference below 0.000001 between block sizes on the same platform. |
| Zeroing and safety | Delay corresponds to the host message. After the settling of the sample-identical dry path, digital silence remains silent, no NaN or Inf values. Isolated test fractative under −45 dB difference relative to the input, from 35 ms after the vowel under −40 dB in the fricative. |
| Real time | Allocation counter and code check for `run` and `process`. Test on documented reference hardware for at least ten minutes at 48 kHz and 64 samples under automation. Identify time distribution, peaks and misfires. The target is zero drop-outs and no time-outs of the DSP in the test. |
| Sound | Level-equal, covert comparisons with real vocal takes on all nine local voices and other, previously unused phrases. Bring the audio copies per comparison to a common level with at least 1 dB of true-peak reserve. Evaluate melody, vocal color, consonants, effect strength and side sounds separately with time stamps. |
| Regression | Measure the amplitude of the additional pulsation and melody-bearing partials separately. Listen to deviations of the tracker over 50 cents. Old half-grid and third tests apply to the compatibility mode. For the new models, derive separate areas from the reference renders and define them before optimization. |
| Release | No open crashes, damaged project states or reproducible misfires. The release of the real-time sound by Johann remains a step of its own. Signature, installation and hosttest refer to the same packages. |
