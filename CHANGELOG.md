# Changes

## 0.9.10 · Local development build

- Rename the plug-in, bundle and build targets to Whisky and Cigars. Keep the existing VST3 classes, parameters and DSP defaults.
- Fit the knobs, meter, switches and preset controls to the new wood and brass panel. Double-click the preset display to restore the default settings.
- Read presets from both previous product directories and back up either previous Windows bundle during an update.
- Add 20 factory presets after the original six. Fit names to the display and recognize matching settings when reopening the editor.
- Couple all four textures through a shared pressure estimate and smooth transitions between light and firm contact.
- Track three broad vowel regions from the LPC envelope. Shape Rasp grain and Creaking releases with the vowel.
- Group Growl pulses by the estimated vocal cycle and remove the fixed half-rate modulation.
- Vary Rattle contact spacing and excite two damped resonances on closure and reopening.
- Preserve mono routing, parameter IDs, latency and the legacy engine. Existing modern presets can sound different.

## 0.9.9 · Local development build

- Let Rattle contacts follow the voice and emphasize upper harmonics on reopening. Reduce the shared low pulse when Growl and Rattle overlap.
- Vary the grouping of Creaking pulses at vowel boundaries. Keep the 112 ms accent limit.
- Preserve the solo Rasp and Growl settings, parameter IDs, latency and legacy processing. Modern sessions using Rattle or Creaking can sound different.

## 0.9.8 · Local development build

- Shape Rasp around individual closures and adapt Growl depth to the sung register.
- Emphasize Creaking at vowel boundaries and vary Rattle contacts with vocal effort.
- Reduce the added signal near full scale. Keep latency, automation, dry audio and legacy processing unchanged. Existing modern sessions can sound different.

## 0.9.7 · Local development build

- Rename the plug-in and bundles to Throat Riot. Retain the VST3 class ID, automation keys, Rasp control and access to older presets.
- Update the Throat Riot faceplate, knob positions, input meter and resize handle.
- Show the stronger Rattle Character as Striking. Saved values, automation IDs and audio processing are unchanged.

## 0.9.6 · Local development build

- Rasp shapes individual vocal pulses in irregular clusters. Growl retains its original grain and rolling motion.
- Creaking varies pulse spacing and strength inside the existing short accents.
- Rattle now uses two moving contact rates, missed contacts and distinct closing and reopening responses. Melodic and Bold retain separate voicings.
- The six controls, saved parameter values, legacy mode and host latency are unchanged. Existing modern projects using the three revised effects will sound different.

## 0.9.5 · Local development build

- Skip unused synthesis filters once their controls fade to zero. Shared pitch, modulation clocks and the delayed dry path keep running.
- Translate the faceplate, editor, preset names and documentation into English. Host parameter IDs and state keys remain unchanged. The Auto display name also changes the name exposed by name-based scripting tools.
- Read Windows and Unix preset line endings, reject malformed values and publish completed presets without overwriting existing files.
- Check Windows module versions before signing and packaging. Development packaging now requires pefile.

## 0.9.4 · Local test build

- On Windows x64, pitch analysis processes 16 lags in parallel. The order of the sums per offset remains the same. The two Arm targets continue to use the portable computation path.
- During the transition to silence, the new engine on Windows x64 limits the computing effort for extremely small filter residues. It restores floating point mode before returning to the host.
- A regression test compares 368 search widths with a direct calculation. The processing of old projects, parameters and latency remain unchanged.

## 0.9.3 · Local test build

- Drag the lower-right corner to resize either view at a fixed aspect ratio. The front panel shows the full version number.
- The core and format of the stored states remain unchanged from 0.9.2.
- The combined Windows package includes the x64, ARM64 and Arm64EC modules. The two Arm builds were compiled on x64 and structurally tested. Their native host tests are still pending.

## 0.9.2 · Local test build

- Creaking expires after 112 ms at the latest. Only after a recovery of the voice is a new accent possible. As a result, a stable vowel does not creak an octave lower.
- The pitch search reads the data in contiguous sections. The compatibility mode remains unchanged.
- The native test host checks changing block sizes, offline renders and optionally the actual ASIO callback on Windows. Twelve vocal takes are available for the local blind comparison.
- The Windows update checks a provided copy before the exchange and can restore the previous installation. The package test checks files, checksums and the exclusion of listening material.

## 0.9.1 · Local test build

- The new engine also reads multiple automation points of a parameter within a block. Each target value applies from the intended sample position and passes through the existing smoothing. The compatibility mode still uses the block limits of 0.2.0.
- The native test host checks dense VST3 parameter sequences and measures the loaded plug-in at 48 kHz with 64 samples under Windows with simultaneous automation.

## 0.9.0 · Local test build

- Rasp and Growl are independent. Creaking, rattle, the two-tier rattle character and Auto can also be automated in the host.
- The Throat-Riot interface uses the graphics provided by Johann Hartmann. Six factory settings and local presets are included.
- The project state contains the engine version. Old Rasp states start with the original characteristic curve. Create a project copy before the changeover.
- The bundle remains mono. At 48 kHz, it reports 96 samples of latency.
- Windows x64 is tested in Cubase 16 with automation, host bypass and reloading. Real-time acceptance of 64 samples, import of old Cubase projects, additional platforms and signed distribution remain open.

## 0.2.0

- A combined controller with transition to low growl from 65%.
