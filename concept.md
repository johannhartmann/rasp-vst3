# Throat Riot – Implementation plan up to version 1.0

Throat Riot is an open-source VST3 for dry, monophonic vocals. Rasp adds a grainy edge and Growl adds a lower rolling texture. Both are independently controllable and automatable. Preserve pitch, vowel identity and intelligibility. Creaking and Rattle provide additional accents. The release targets are a signed universal macOS package and a signed Windows bundle for Intel, AMD and Arm.

**Experimental vocal model.** The [source-model study](research/VOCAL_MODEL.md) covers issues #3–14. The 24 kHz variant requires `THROAT_RIOT_VOCAL_MODEL=ON` in a separate build directory. Keep the current sound for release builds until the blind listening results support a change.

**Listening experiment 0.9.11** remains separate from the default build. See the [authenticity plan](research/AUTHENTICITY_PLAN.md) and [blind listening report](research/LISTENING_011.md).

**Current source build 0.9.10** couples the four textures through a shared estimate of pressure and the vowel envelope. Growl follows the vocal cycle. Rattle changes its spacing and resonances with the voice. See the [listening comparisons](docs/voice-lab.md#0910-listening-notes).

**Version 0.9.9** moves Rattle toward the upper partials, varies Creaking pulse groups and limits the low pulse shared by Growl and Rattle. See the [listening results and timing checks](docs/voice-lab.md#099-listening-notes).

**Version 0.9.8** revises the four live textures and softens peaks added by the effect. The [voice lab notes](docs/voice-lab.md#098-listening-notes) cover the Windows x64 listening comparisons, signal checks and limitations. The latency, automation and legacy engine stay unchanged.

**Version 0.9.7** uses the updated Throat Riot layout. Version 0.9.6 revises the live Rasp, Creaking and Rattle algorithms. See the [vocal comparison](research/LIVE_096.md). The last Cubase and ASIO evidence below applies to **0.9.4**. The six sound parameters and the separate host bypass are implemented. Creaking sets short accents of maximum 112 ms. The new engine takes into account all automation points of a block. For the test project with two instances and automation stored in Cubase 16 with 0.2.0, the rendered signal remained sample-identical after the update to 0.9.1. The common Windows package includes x64, ARM64 and Arm64EC. In Cubase 16 x64, the updated editor and the export are checked with the installed package. The optimized pitch analysis and the treatment of decaying filter residues delivered the same export as 0.9.3 on the test track in Cubase. In the ASIO test, the plug-in remained in the time budget with 128 samples. The entire callback missed it once. For 64 samples, there were deadline violations in the first run. In the repetition, all 450,000 blocks passed, including callback. The control without a plug-in missed the deadline once. Structural tests have been carried out for the Arm modules to date. The [Test documentation](WINDOWS.md) separates the locally tested functions from the open release. The [user guide](README.md) describes the built-in layout.

**Historical status at [4d936c8](https://github.com/johannhartmann/throat-riot/commit/4d936c8b85393b4abeffb0931939aefc53370f14).** The [0.2.0 plug-in](src/ThroatRiotPlugin.cpp) used a single control with the [legacy DSP](src/ThroatRiotDSP.h). The other textures were offline Python renders. The [CI run](https://github.com/johannhartmann/throat-riot/actions/runs/52819318152) passed CTest and Steinberg Validator on macOS ARM64, Windows x64 and Windows ARM64. Signal tests ran on Mac ARM64 and Windows x64. Cubase acceptance was pending at that point.

**Pending acceptance tests** include stable live operation, Johann’s [Listening approval](WINDOWS.md#listening-comparison) and the signed platform packages. For local comparison, there are twelve vocal takes, including three other phrases outside of calibration.

[Controls for the design team](#controls) · [Implementation stages](#order-and-scope-of-delivery) · [Acceptance](#common-acceptance-criteria) · [Research](#research-status-and-historical-measurements)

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

## Order and scope of delivery

The version numbers are planning goals. Each stage ends with a testable stand. Platform work and signature samples can run in parallel with DSP development after the backup of 0.2.0.

| Stage | Results | Prerequisite for the next step |
|---|---|---|
| 0 · Starting point | Reference project, statuses, comparative render, licensing inventory | Old projects can be tested reproducibly. |
| 1 · Build and tests | Native test hosts and five target architectures | Each host demonstrably loads its module and renders through the VST3. |
| 2 · 0.3.0 | Real-time core, Rasp and Growl, compatible charging | Single controller and combination pass sound, condition and real-time tests. |
| 3 · 0.4.0 | Creaking, Rattle and Automatic Accents | Voices remain recognizable, manual interventions remain possible. |
| 4 · 0.5.0 | Own editor, presets and automation | The host, editor and saved state match. |
| 5 · 0.9.0 | Installable, signed test version | Installation, project change and restoration checked on all goals. |
| 6 · 1.0.0 | Public source and binary publication | The packages actually delivered are the final acceptance. |

### Level 0 – Ensure sound, host contract and rights

1. **Freeze the initial version.** From the reference commit with the [Existing build instructions](README.md) building. Log compiler, SDK, DPF revision, commit, module path, and checksums. Keep version 0.2.0 as a locally re-installable comparison package.
2. **Record the host contract.** In the native test host, read out Component and Controller ID, Parameter IDs, Names, Value Ranges, Start Values, Buses and Latency. Create a Cubase test project with a monotrack, an instance at 35%, a second with automation from 0 over 50 to 100%, and bypass. Securing conditions and bounces. Close with 0.2.0, reopen and render again. Project copies with user footage remain local.
3. **Ensure sound reference.** Document the locations mentioned in the next table with source hash, control profile, time window and level. With identical input later switch between original, offline model and rendered VST3. Report missing local recordings as omitted auditory examination. In the public CI, technical tests can be carried out without private audio data.
4. **Prepare open source.** MIT is the proposal for its own code. After approval by the rights holders, root-`LICENSE`, README, package and `DISTRHO_PLUGIN_LICENSE` Update together. In the current build, the MIT release for own code and the front panel is implemented. Check DPF-, travesty- and, if applicable, other supplied information. [Examples](examples/README.md), [Foreign materials](research/references/README.md) and separately identify derived images. Do not distribute CVT or EMVD recordings in the plug-in or release archive.
5. **Check signature ability early.** Apple and Microsoft developer accounts are available. Invent responsible team, roles, certificates, expiration dates and access to the release job. Signing, timestamping and verification on an internal test package. The accounts alone do not occupy an operational signing chain. Details are in stage 5.

#### Sound references for porting

| Function | Comparative material | Listening decision |
|---|---|---|
| Rasp | [EMVD 11 Mid-March](build/phrase-motion/mid11/rasp.wav), 1–4,4 s, and that [Ah](examples/input/ahh.wav) | The edge sits in the vowel. No periodic humming, no audible octave jump. |
| Melodic Growl | [EMVD 3 High](build/phrase-motion/emvd_high/growl.wav), 10,5–13,9 s | The rolling arises within the note and detaches before its end. The Extreme [Death growls](research/references/EMVD_ANALYSIS.md) Mark the unwanted boundary. |
| Creaking | [Creaking](build/phrase-motion/emvd_high/creak.wav) and [CVT interpretation](research/references/cvt/ANALYSIS.md) | Short creaking on the edge of a vowel. The subsequent note sounds free again. |
| Rattle | [Rattle comparison](research/RATTLE.md), in particular 5–20 s of assembly | “Melodic” is the preferred variant. “Striking” remains a selectable stronger color. Little can happen on airy tones. |
| Phrasing | [Manual automation](research/VOCAL_MOTION.md) and [Auto](research/PHRASE_MOTION.md) by the same nine voices, if any | Clear commitment, emphasized vowel, free ending. Fast syllables and vibrato must not trigger a sequence of random new accents. |

CVT-Distortion serves as an auditory model for Rasp. For 1.0, no additional distortion controller is provided. Only human-sung voices count for the sound decision. Measurement signals test the technical function. The relative links under `build/` are created in the local rendering according to the linked research instructions.

### Level 1 – Native builds and tests before the DSP rebuild

[CMakeLists.txt](CMakeLists.txt) and [GitHub Actions](.github/workflows/build.yml) The basis remains. C++17 and DPF are retained. Check the DPF adjustments when configuring for unique hits. Derive version and packet metadata from a common version specification. Provide a separate build directory and a suitable native test host for each architecture.

| Host process | Path below `throat-riot.vst3/Contents/` | Concrete proof |
|---|---|---|
| macOS Apple Silicon | `MacOS/throat-riot` | Universal Binary contains arm64 and x86_64. ARM64 host loads the arm64 share. |
| macOS Intel | `MacOS/throat-riot` | Load the same bundle on an Intel Mac in an x86_64 host. |
| Windows x64 | `x86_64-win/throat-riot.vst3` | PE 8664, regular x64 module in the x64 host. |
| Windows ARM64 Classic | `arm64-win/throat-riot.vst3` | PE AA64, classic ARM64 module in native ARM64 host. |
| Windows 11 Arm with Cubase | `arm64ec-win/throat-riot.vst3` | Arm64EC host, module with x64 identifier and hybrid feature, actually log loaded path. |

- **Windows x86** The main plan is Intel/AMD x64. Real 32-bit x86 is a separate option for a designated 32-bit host. For this, Win32 would be, `x86-win`, PE 014C and its own 32-bit test run is required.
- **Arm64EC** Configure explicitly. At the pinned DPF `dpf_add_plugin` The architecture `DPF_VST3_ARCHITECTURE=arm64ec` Set and expand the project-specific Windows path selection. Compiler goal about `_M_ARM64EC`, final EXE and DLL about `link /dump /headers` check. First test a pure EC bundle, then the combined bundle. A successful scan with a loaded x64 replacement does not count as a native arm test. Details and sources contain the [Build research](research/OPEN_SOURCE_BUILDS.md).
- **macOS** Configure with both architectures, both parts with `lipo` and dependencies with `otool` check. Set minimum version only after installation sample. Ad hoc signatures remain for development builds.
- **Test host** under `tests/` with the pinned Steinberg hosting sources. Open complete bundle, select class, activate mono buses, feed in parameter drives, read out latency, render audio, save/load status and unload multiple times. Output results as WAV or float data and JSON. The measurements from [check_vst.py](tests/check_vst.py) It can be used for both host paths. This closes the ARM64 gap without Python hosting dependency.

**Acceptance.** The CI report contains per architecture commit, toolchain, loaded module, CTest, validator, signal comparison and packet hash. A skipped host test remains visibly open. Reproduce and classify the unloading issue in the [baseline evidence](#baseline-evidence-and-pending-acceptance).

### Level 2 – 0.3.0 with separate Rasp and Growl

**2a. Compatibility first.** [ThroatRiotPlugin.cpp](src/ThroatRiotPlugin.cpp) It is still the thin DPF adapter. The previous algorithm [ThroatRiotDSP.h](src/ThroatRiotDSP.h) encapsulate unchanged as a compatibility mode. The [Identifiers](src/DistrhoPluginInfo.h) `RaAu`, `Rp01`, URI, VST3 classes and the mono input and output. The parameter ID measured in the host is decisive. Do not take the DPF index 0 unchecked as a VST3-ID.

Introduce the first two [controls](#controls) in 0.3.0. Rasp keeps the symbol `rasp`, the existing ID, the position and in the old mode the full 0.2.0 characteristic. From 0.4.0 follow Creaking, Rattle, Rattle character and automatic in this order.

Add new parameters only. Before editor or program changes, compare the IDs generated by the DPF adapter again. A versioned state contains mode, values, and schema. New instances start in the new mode. When reading in a valid old state without a version field, select the old path. Treat damaged data separately. A mere 35% value does not identify an old project. Prove the distinction with real DPF states and Cubase automation prototype. If the adapter cannot report old states, first expand its read path. A changeover of old instances takes place consciously and on a project copy.

**2b. Real-time core.** An independently testable core under `src/dsp/` build up. The sequence of the processing is fixed.

1. `prepare` reserves ring buffer and filter states for the sampling rate. `reset` resets history and deterministic random states. In the audio path, effort and memory remain limited. No allocations, locks, file operations, or Python calls in `run` and `process`.
2. Delay the dry signal in full bandwidth. In parallel at the input, determine level, pitch, periodicity, envelope and vocality. Rapidly reduce the effect in the case of uncertain pitch, breath, fricatives and silence. Do not follow from the processed output.
3. Share LPC analysis and inverse filtering. Ensure stable coefficients and limited time shifts. The existing analysis around 12 kHz versus the 24 kHz analysis of the [Offline model](research/vocal_motion.py) Check for altitude loss, aliasing and CPU costs.
4. **Rasp** changes the existing excitation irregularly and emphasizes the middle and upper partials. Protect deep components. **Growl** modulates the same excitation more slowly, with a slightly pitch-dependent rate and changing depth. The rigid third coupling remains in the old mode. No additional audible bass oscillator.
5. The differences lead through the estimated formant envelope, align in time and add separately metered to the dry signal. Intercept excessive peaks in the effect portion. Zeroing of all sound controls delivers the original after latency compensation. Loudness adjustment of the audio files remains a test step outside the plug-in.

**2c. Latency decides.** The 96 samples at 48 kHz are the initial value of 0.2.0. Document the measurement window, response time and actual signal delay separately. Compare prototypes with 0, 5 and 10 ms additional foresight based on the same vocals. Choose the smallest budget. For the active configuration, calculate a fixed total latency of filters, resampling and forecasting, the host by `setLatency` Report and check with an impulse. Delay the old path accordingly at common higher latency. Control rides do not change latency.

**Acceptance.** Old projects provide the reference sound after latency compensation. For new instances Rasp alone, Growl alone, both together and check all controllers to zero by the built VST3. At the top stop, evaluate melody note and additional movement separately. The level balancing shall not obscure an ineffective control.

### Level 3 – 0.4.0 with Creaking, Rattle and Phrasing

Implement these three functions individually and listen before the combination.

| Offline method | Implementation in the running audio stream | Counter-sample |
|---|---|---|
| [Creaking](research/phrase_motion.py) on known vocal margins | Initiate brief alternations of successive cycles at voiced onsets or when the level decreases. Limit duration and only trigger again after recovery. | Allow short accents, discard permanent tilting into the underoctave. |
| [Rattle](research/rattle_motion.py) With a known vowel length | Couple rapid motion around 73 Hz with slower, uneven groups around 5–9 Hz. Build only after stable voice. Moving resonances with causal filters and smoothed frequencies. Protect deep and airy voices based on their band energy. | On the Ah, EMVD 3 High and the soft voice test both characters against the previous group version. No uniform tremolo or additional nasal sound. |
| [Phrase control](research/phrase_motion.py) with access to the entire signal | Derive states for rest, use, tone and ending from past data and fixed forecast. Statistics on level sliding. Bridging short confidence breaks. Weight the Growl earlier and the finer grain later. | Treat the Ah as a gesture. Abrupt truncation, long note, vibrato, alternation between quiet and loud and fast syllables must not produce trailing impulses. |

The automatic scales only released sound components. A zeroed controller shall remain muted. The hand-travels of the listening series serve as a musical target curve. The end of a coming note can only be estimated live. Record deviations with time stamps. Use the same latency and state logic for playback and offline bounce.

**Acceptance.** Test each function individually and all together at low, medium and maximum dosages. When held and changing tones, the roughness demonstrably change, without audible clicks when switching on and off. The combination must remain stable even with simultaneous automation.

### Level 4 – 0.5.0 with editor, presets and operation

- First, keep the generic host editor as a reference. Then build a scalable editor with DPF/DGL. Rasp and Growl are in the foreground. Creaking, rattle, character and automatic form a second area. Clearly mark the old mode.
- The host and editor use the same parameter model. Test values, unit, keyboard input, reset, focus, control gestures and undo in the host. Ads for input levels and active effect read only limited, block-free transmitted data. No GUI work in the audio thread.
- Start presets for discreet grit, melodic reels, short creaks and both store rattle colors with relative values. Presets do not contain recordings or machine-specific paths. Limit invalid values and safely handle unknown fields.

**Acceptance.** Select preset, change values by host, write and read automation, open and close editor repeatedly, save multiple instances, reload project and check against the saved bounce. Even without an open editor, the sound must remain identical.

### Level 5 – 0.9.0 as a signed release candidate

**Apple and Microsoft are available as developer accounts.** Perform an internal signature sample for both paths in level 0. Only shared release jobs get access to the keys or services they need for a short time. No secrets in the repository, logs or builds of foreign pull requests.

| Package | Manufacture and signature | Installation test |
|---|---|---|
| `throat-riot-<Version>-macOS-universal.pkg` | Sign finished Universal Bundle with Developer ID Application, Hardened Runtime and timestamp. Sign installer with Developer ID Installer. PKG with `notarytool` Submit, check acceptance, pin and validate tickets. | Download on separate Macs, check signature and gatekeeper, under `/Library/Audio/Plug-Ins/VST3/` Install, load both architectures. |
| `throat-riot-<Version>-Windows.zip` | Sign, verify and individually sign x64, ARM64 and Arm64EC modules with authentic code and timestamps as a `throat-riot.vst3` Package with common resources. Check existing certificate or unlocked publicly trusted signing profile. | Unpack on clean systems without developer tools, under `C:\Program Files\Common Files\VST3\` Install, check runtime dependencies and real loaded path per host. |

For the Windows signature, the availability of the selected certificate or service is still open. For Microsoft Artifact Signing, clarify identity verification and profile permission in advance. See also [Microsoft Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart), [Apple Developer ID](https://developer.apple.com/help/account/certificates/create-developer-id-certificates) and [Apple Notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).

**Acceptance.** Check from the finished downloads on each destination reinstall, update from 0.2.0, scan, insert, automation, save, reopen, export, remove and return to the previous version. Cubase on Apple Silicon, Windows x64 and Windows 11 Arm actually operate. Check Intel Mac and classic Windows ARM64 with matching native DAWs. Pro test OS, host version, process architecture, module path, result and open findings.

### Level 6 – 1.0.0 Release and maintain

1. Mark a verified commit. From this stand the candidates build and sign. Identify the accepted files by checksum and publish them unchanged. When corrected, create a new candidate and repeat affected tests.
2. Source status, bringing both packages, SHA-256 checksums, licenses, proofs of origin, tested systems, known restrictions and change protocol together in one GitHub release. Provide installation, update, uninstallation and return instructions.
3. README and contribution guide to expand with local builds, test commands and an error template. For regressions, reproduce first with the same host version and a project copy. Record the error case as a repeatable test before the correction.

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

## Research status and historical measurements

The following sections document the development up to the plan described above. In the event of divergent decisions, the implementation of the phased plan shall apply.

### Listening research according to version 0.2.0

**Rattle update** — The [new Rattle models](research/RATTLE.md) add Melodic and Bold to the third series. The local listening page includes all four versions.

The four compared [EMVD death growls](research/references/EMVD_ANALYSIS.md) John was too extreme. The [Eight CVT examples](research/references/cvt/README.md) Creaking, distortion, rattle and melodic growl were used as listening references in the development of the models.

**Third listening series.** The [Automatic phrase control](research/PHRASE_MOTION.md)
Rasp and Growl on sung vowels. Creaking and the two Rattle models at that time
remain audible individually. The [Listening page](build/phrase-motion/index.html) Contains
Nine voices and the previous hand versions, if available.

**Second Listening Series.** The [New offline models](research/VOCAL_MOTION.md)
process the excitation before restoring the vocal resonances.
On six voices, fixed control values and time-targeted rasp and
Growl accents compared. The assistant prefers the targeted accents.
The real-time path remains at 0.2.0.

**Implemented as an offline experimental series:** 36 attitudes on four human
Takes compare phase-stable overtone motion, separately dosed Growl with
different rates, creaking/rattle accents and operational envelope curves. An additional
Rasp variant allows low movement of low partial pitch levels for low-overtone voices.
All audio copies are adjusted to −23 LUFS. Rasp and Growl Combine
additive; the existing real-time DSP and the host contract remain unchanged.
[Listening page, procedures and test limits](research/CVT_EXPERIMENTS.md).

**Listening to the first series.** The melody is usually recognizable.
On the phrases Rasp is often too weak, with stronger Growl it disturbs
uniform whirring. First, a clearer one with the vowel
Try roughness offline. [Listening notes and cross-rehearsals](research/CVT_LISTENING_NOTES.md).

**CVT interpretation:** The eight examples provided show sections
melodic overtone grid together with additional intermediate structure. Local
Growl envelope maxima around 87 Hz for a grid candidate around 267 Hz and around
55–60 Hz in a candidate around 414 Hz motivate a counter-trial to
rigid third-coupling. This resulted in the following offline variants: Rasp with stable carrier phase
and moving overtone balance; Growl with weak additional modulation and separate
an adjustable rate, initially without a strong pulse train of its own. Rattle and Creaking
There are additional options. These are acoustic experimental hypotheses, not
confirmed anatomical models or own listening judgments.
[Analysis, limitations and experimental plan](research/references/cvt/ANALYSIS.md).

For Soul-Rasp in the center of the controller, the previously preferred deep grain is produced by the irregular redistribution of energy between existing partials. In the isolated depth range, the rough edge was audible. She went down in the whole vowel. The new comparison checks whether the same movement in neighboring overtones makes the edge more audible. The two full-sound versions at that time are documented as early listening comparisons. [Reproducible experiment and time stamps](research/README.md)

### Controller and signal path of 0.2.0

The controller controls two independent processing operations of the estimated excitation. Up to and including 65%, only the new Rasp processing is active. Between 65 and 98% it blends continuously into the growl. Above this, only the pronounced Growl model is used. The depth of the dry voice effect continues to follow the smoothed controller value.

**Granular clay.** The period tracker anchors the processing at the estimated closing times. Individual pulses are slightly shifted, weighted to different degrees and compressed in time in the region of the closing edge. A short delayed portion of the same residuum changes the steepness of the flank. The disturbances occur in irregular groups that subside over about 21 ms. The probability of a new group is linked to the elapsed time. The parameters change smoothly between adjacent closing events. The input level curve influences the strength of these changes. The measured formant envelope filters the difference from the original excitation. Consonants benefit from the same vocality check as in 0.1.0.

**Growl at the top.** The lower pulse sequence continues to follow every third cycle. It has its own random state for variation. With the recorded "Ah", the change in the output signal between 0.1.0 and 0.2.0 is 100 % approximately 136 dB below the output level of the old version. Level alignment, dry zero and plugin latency remain separate test cases.

| Comparison at 240 Hz input frequency, 48 kHz, controller 35 % | 0.1.0 | 0.2.0 |
| --- | ---: | ---: |
| Energy at the half-grid lines versus the integer harmonics | -18,8 dB | -32.9 dB |
| Half-grid lines compared with neighboring comparison bands of equal width | +22,3 dB | -1,0 dB |

The second measurement shows what has changed tonally. In the old version, narrow, evenly distributed intermediate lines stood out clearly. In the new version, the additional energy is distributed wider. At the same time, the test checks the minimum energy outside the fixed grid. A muted effect could thus not meet the requirement for the center position. The test signals prove the changed behavior. Stylistic fidelity is decided by the level-adjusted auditory comparison with a naturally roughened vocal phrase. [Signal test](tests/check_vst.py) · [Listening Comparison and Render Instructions](examples/README.md)

### Why a second vibration?

Traser et al. observed a change from two to three glottal cycles per supraglottic cycle during a glissando during the growl of a professional singer. The lower vibration remained approximately at the same frequency, while the sung pitch increased. An additional pulse each of three input periods could accordingly be audible as a second vibration *in* the voice. The fixed relationship in the prototype is a simplification of this individual case observation. [Traser et al., 2025, Section 3.1.3](https://doi.org/10.1098/rsif.2025.0086)

Bailly et al. found periodic and aperiodic movements of the ventricular folds as well as different interactions with the glottal vibration in recordings of five people in different vocal gestures. Loscos and Bonada have already demonstrated an audio transformation in which amplitude and phase patterns of subharmonics determine roughness and growl. This motivates the work on pulse shape, coupling and deployment time. The implementation described here is an acoustic model. [Bailly et al., 2014](https://pubmed.ncbi.nlm.nih.gov/24687091/) · [Loscos & Bonada, DAFx 2004](https://dafx.de/paper-archive/2004/P_049.PDF)

### Signal model of the first version (0.1.0)

The input is retained as a time-adjusted original track in full bandwidth. In parallel, an analysis and effect path runs at around 12 kHz.

1. **Recognize period.** Every 6 ms, a normalized autocorrelation with a 24 ms comparison window estimates the period in the range of approximately 58 to 720 Hz. A continuous comparison with the previous period checks the local vocality. Uncertain periodicity, low energy and rapid increases in levels reduce the effect.
2. **Expose excitation.** An LPC grating filter of order 14 estimates the spectral envelope of the voice. Inverse filtering provides the residue as an approximation of the excitation. Strong local residuum peaks pull the phase of the pulse counter to the suspected closing phase.
3. **Change the pulses.** In the lower and middle control ranges, the weight of adjacent cycles varies. Small, period-to-period smoothed time and level changes loosen up the alternance. In the upper region, an asymmetrical second pulse sequence with a short closing pulse and a longer return is added. Its strength follows the measured residual energy. At the same time, it changes the amplitude of the original pulse train.
4. **Resynthesize the difference.** The synthesis filter impresses the estimated spectral envelope on the difference between changed and original excitation. The effect path is extrapolated and added to the delay-adjusted original voice. The random process controls individual pulses, an additive noise signal is unnecessary for this.

| Controllers | Listening objective and measurable behavior |
|---|---|
| 0 % | After the transient settling, bitidentically to the latency-compensated original. |
| 20–50 % | Slight to pronounced rough edge The alternating pulse strength can generate components in half the fundamental frequency grid. |
| 58–96 % | The three-way coupling runs in continuously. The second pulse sequence increases in volume and shapes the interharmonics. |
| 100 % | At 180 Hz input fundamental frequency, a pulsation around 60 Hz with partials at approximately 120 and 240 Hz should be audible. The sung melody note should continue to be perceived at 180 Hz. |

**Boundaries.** The frequency range describes the search space of the tracker. Octave errors, very short notes, duplications, reverberation, and already heavily touched or irregular voices can interfere with the estimate. The analysis takes about 40-45 ms of voice-like progression from silence. The reported audio latency at 48 kHz is only 96 samples (2 ms). The lower part can appear as a voice of its own at high notes. A reference comparison must make precisely this error recognizable.

### Listening Finding 0.1.0: The Middle Already Sounds Like Growl

The first auditory comparison missed the musical goal in the lower and middle control area. The desired soul rasp should be perceptible as a grain in the sung tone. At 0.1.0, a deeper, more regular pulsation occurs even before the actual growl.

Below 58%, the explicit third oscillator is hidden. In this range, the DSP attenuates alternating tuning pulses. At an input frequency of 180 Hz, the pattern is repeated 90 times per second as long as the vowel is considered sufficiently periodic. This creates a half-grid between the original harmonics. The random ones change its depth and the pulse times. A regular component remains.

**Control test with DSP 0.1.0.** Three otherwise identical renders of a synthetic 240 Hz vowel, at 48 kHz and 35% control position. The summed power was measured in narrow frequency bands around the half-raster lines (120, 360, 600 Hz, etc.) relative to the integer harmonics up to just under 2.9 kHz. Analysis window 0,5–1,5 s, Hann window, bandwidth ±4 Hz.

| Variant | Half grid relative to the harmonic grid |
| --- | ---: |
| 0.1.0 unchanged | -18,8 dB |
| Alternating amplitude term switched off | -45,4 dB |
| Random time and depth fluctuations disabled | −18,4 dB |

The same intervention on the recorded “Ah” from the auditory comparison reduces the RMS distance to the dry signal by 6,3 dB (alternance off) or 1,1 dB (random off) at 35 %. These are two separate interaction interventions. The values do not measure perceived naturalness or percentage contributions. The previous spectral tests test the controllable Growl. A separate weight test for Soul-Rasp in the middle range was missing.

**Development decision from the experiment.** The 1:3 model for the upper stop received. Develop the lower and middle areas separately. As first comparison variants, test (a) irregular, time-limited deviations of individual pulses and (b) changes of their closing edge at a stable average pitch. With a held note and a soul phrase compare whether with comparable roughness the melody note remains in the foreground, the friction belongs to the vowel and can plausibly use on stressed syllables. A single singer or recording does not occupy a unified physiological mechanism for Soul-Rasp.

A spectral analysis of Charley Patton’s blues voice distinguishes consistent fine irregularity from distinctly pronounced subharmonics on single louder syllables. For Soul, Otis Redding’s Heidemann describes rough accents and a different coloration in quiet passages. These are indications for the design of listening tests. [Cocks, Section 4](https://www.hfm-weimar.de/popvoices/media/patton_charley/patton_charley.pdf) · [Heidemann, Section 3.8](https://www.mtosmt.org/issues/mto.16.22.1/mto.16.22.1.heidemann.html)

### Baseline evidence and pending acceptance

The following measurements are from prototype 0.1.0 on 30. December 2026. They serve as a historical reference for the amended DSP.

- The Linux VST3 build at the time passed 47 of 47 Steinberg validator tests. The end-to-end test with an independent host tested dry passage, silence, simulated fricatives, block sizes, and third partials. When unloaded, DPF reported a reference counter warning in this host.
- For the 240 Hz test vowel and 48 kHz, the combined performance of the interharmonics of the third grid relative to the original harmonics was −32.0 dB with 40% and −6.8 dB with 100%. During the transition from a test vowel to high-pass filtered noise, the error energy from 35 ms after the change was −122.9 dB relative to the noise segment. Both values are bound to these test signals.
- A Linux-built ARM64-macOS bundle was structurally tested and signed ad hoc. The first test stage included a Linux host. In the following GitHub action runs, the DSP was tested on all three target platforms with the native Steinberg validator. The decline in Cubase and a blinded listening test with paired singing takes are pending.

For the repository start, both Windows modules were crosscompiled from the same DSP and adapter booth under Linux. The generated PE32+-DLLs have the machine identifiers `0x8664` (x64) and `0xAA64` (ARM64) and export each `GetPluginFactory`, `InitDll` and `ExitDll`. The CI builds platform and validator once again natively. On Windows ARM64, the native DSP test and Steinberg’s ARM64 validator are running. Complete spectral end-to-end acceptance in the ARM64 host remains a first task because the current workflow skips the Python host on Windows ARM64.

### Test catalogue for 0.2.0 and test proposals at that time

**1. Detecting platform parity in the event of sound changes.** Create a native build on macOS ARM64, Windows x64 and Windows ARM64 from a fresh checkout. Examine the architecture of the actual module binary. Steinberg validator and end-to-end signal test against exactly this bundle run in a process of target architecture. If a Python host is missing for Windows ARM64, run the same test signals and criteria with a native ARM64-VST3 test host. Per run commit, host architecture, build configuration, test protocol and packable bundle together. Limit and document the occurrence of the repeated loading and unloading unloading warning. A passing DAW test requires an actual pass in the relevant DAW.

| Test case | Acceptance for the first work step |
|---|---|
| 44.1 / 48 / 96 kHz, controller 0% | Samples identical after host latency compensation. |
| Silent and dry fricative, 100 % | Silence remains silent. In the isolated synthetic silk sound, the differential energy is below −45 dB relative to the input. After one vowel, it is below −40 dB in the synthetic fricative from 35 ms. |
| Medium 35 / 50% | Prominence of the half-grid over its neighboring bands at a maximum of +6 dB over all nine combinations of pitch and sample rate. At the same time, sufficient signal change must remain measurable outside the grid. |
| Test vowels at 120 / 240 / 450 Hz | At 100%, the ratio for the third interharmonics is above −38 dB and at least 3 dB above the 40% position. Thresholds refer to fixed fixtures. |
| Same input, block size 32 and 1024 | Maximum sample error below 0.00001. The effect produces finite samples. |
| Automation and project status | An audible ride from 0 over 50 to 100% can be played. After storing and reopening, the set parameter value is retained. Log scan, insert, render and reopen per target platform. |

**2. Deciding with real singing.** The same person sings short phrases clean and of course rough. Cover vowels, vibrato, glissando, jumps and changes from S, Sch and T sounds to vowels. For the same Clean-Takes render versions at 0, 40 and 100% and adjust them in loudness. Separately evaluate in random order whether the growl belongs to the voice, whether the melody note remains stable and on which syllables artifacts stand out. Listen to the natural take as a style reference. Record the times and the type of errors per recording and controller position.

**3. Refine after finding.** First compare 0.2.0 with the reference phrase at the same level. Strike the tone changes, the period and phase tracking examine first. Sounds the second pulsation like a separate bass voice, comparing fixed 1:3 against a transition between 1:2 and 1:3 with limited natural frequency. With identical vocal takes and the same level, it is decided whether the additional model complexity brings an audible advantage.
