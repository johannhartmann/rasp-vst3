# Local voice lab

Run `.\voice-lab.cmd` on the development PC. It starts the listening page on [127.0.0.1:8769](http://127.0.0.1:8769/) or opens the running instance. Stop the service with `.\voice-lab.cmd --stop`. The server binds to loopback only. No Cubase session, audio driver, installation or internet connection is needed for rendering.

For sample-level checks against a previous build, see [Audio inspection](audio-quality.md).

## Compare a change

1. Select **Reeve** or **Sophie** and a setting. **Voice setting** recalls the settings chosen for that singer in Cubase. Use **Growl · 70%** and the **Line** loop on Sophie to check the lower pulse on a high note.
2. Start playback with **Play**. Keys **1–4** switch between dry input, the fixed local reference, the current build and the original Cubase print at the same playback position. The last option is available for recorded settings only. Click the waveform to seek. Short loops fade the edges over 5 ms during playback.
3. Adjust the controls. Release a slider to render again. Save WAV downloads the selected full, level-matched phrase. Use **Current** to hear DSP edits.
4. After changing C++, run `.\voice-lab.cmd --build` and click **Render again**. The host reloads the bundle for each new request. Restart the lab after changing Python, the project version, or the reference files.

The renderer feeds the original mono Float32 signal at 48 kHz into a fresh native VST3 host with 128-frame blocks, applies the six controls at frame zero and removes the module's reported latency. Each phrase is matched to −23 LUFS or lower for 1.5 dB of peak headroom at 4× oversampling. The sample comparison uses raw native renders before level matching. Cubase captures have a different processing history. Use them for listening, not a null test.

The orange markers show where Praat loses a voiced frame or moves more than 50 cents from the dry estimate. The percentage covers voiced frames of the full dry phrase in 10 ms steps. A subharmonic can confuse the tracker even when the lead note is audible.

## Blind listening with private human vocals

Use a new folder for each run. Two builds with the same version are labeled reference and candidate. Check the module hashes after voting. The local baseline is 0.9.10. The normal lab shows versions and measurements, so close it during a blind trial.

```powershell
.\.venv-research\Scripts\python.exe tests\voice_trials.py examples\input\ahh.wav --out build\voice-lab\blind-ah --start 0.1 --seconds 2 --bundle local\omnivocal\0.9.11\throat-riot.vst3 --version 0.9.11
Start-Process build\voice-lab\blind-ah\listener\index.html
```

The example uses a private candidate on the development machine. For another build, set the bundle and version accordingly. Omit both options to use a new source build. To audition the archived experiment in the interactive lab, run `.\voice-lab.cmd --bundle local\omnivocal\0.9.11\throat-riot.vst3 --version 0.9.11 --port 8770 --open`.

For the [experimental vocal model](../research/VOCAL_MODEL.md) use the separate build and port below. **Current** uses the candidate and **Ref** uses the frozen reference. The second command makes blind trials without requiring the private lab fixtures. To compare [the two experimental Rasp versions](../research/VOCAL_MODEL.md#second-pass-on-high-rasp), replace `--variant memory` with `--against previous-rasp --variant v2` and use a high vocal take.

```powershell
.\voice-lab.cmd --bundle build\vocal12\bin\whisky-and-cigars.vst3 --port 8771 --open
python tests/voice_trials.py examples/input/ahh.wav --probe build/vocal12/whisky-and-cigars-probe.exe --variant memory --out build/blind-memory --effect rasp --depth 35 --depth 55 --depth 100
```

Pass one or more mono 48 kHz WAV files. Each input is processed at 50, 75 and 100% with Auto off for Rasp, Growl, Creaking and both Rattle characters. Repeat `--effect growl` or `--depth 75` with different values to select a subset. By default the listener hears each full phrase. Use `--initial --effect rasp --effect growl` for 55% Rasp and 50% Growl separately, or `--auto 100` to test Auto. For a second pass after judging intensity, supply one effect and one depth, for example `--effect rasp --depth 55 --candidate-depth 75`. Keep that session separate. Excerpts start at `--start` seconds and stop after `--seconds` or the end of the file. Full phrases share a common loudness target with peak headroom. This does not equalize the perceived amount of roughness.

For a first approximation to matched strength, add `--match-residual`. The reference knob stays fixed. The candidate uses up to five renders to minimize the difference in residual energy relative to dry after removing the least-squares dry gain. A difference above 1 dB produces a warning. Check `residual_gap_db` in the screen and both sets of controls in the private key. Spectral changes and timing also contribute to residual energy. Still ask for intensity ratings and repeat mismatched pairs with `--candidate-depth` in a new session.

Open `listener/index.html` in a separate browser profile for each listener. Only this subfolder contains the blinded material. Keep the parent directory away from listeners. In the generated page each file plays dry, A and B. Use the Dry, A or B buttons to jump to the corresponding passage. Use headphones at a fixed listening level. Replay as needed and vote before checking any other files. The browser saves progress locally on this device. Download the votes before clearing site data or moving the folder. Match the `trial` numbers to `key.json` after voting. The key includes the seed, A/B assignments, source hashes and hidden repeat and identical trials. Check identical pairs for false preferences and repeats for consistent ratings. Exclude both controls from the primary comparison. Keep the entire folder and vote export private.

The numbered folders contain the matched full phrases as `D.wav`, `0.wav` and `1.wav` for dry, reference and current. `screen.csv` holds technical measurements of the unadjusted renders. Check the [listening protocol](../research/AUTHENTICITY_PLAN.md) before interpreting results.

The pitch tracker can stay on a lower octave between two separated accents. Keep `longest_ms` and `start_s` as the original disagreement and the time of its first frame centre. Within that run, `unchanged_ms` counts 10 ms steps whose surrounding 40 ms match the dry audio exactly at float32 precision. Across the whole take, `longest_changed_ms` gives the longest uninterrupted disagreement where every window contains at least one changed sample. Even an inaudible difference counts. Review the waveform and the lead harmonics before treating any of these flags as audible pitch loss. Pitch percentages are blank on entirely unvoiced inputs.

To score one or more complete vote exports, use the same output folder and list the downloaded JSON files after `--score`. Exact duplicate answers are rejected. The organizer must verify listener independence. The report checks that the file belongs to this session. It displays the labels and preferences on repeats, then the identification counts, raw medians and preferences on correctly identified pairs rated equally strong with nonzero intensity on both sides. A mismatch or an absent effect counts as a failure even if the listener prefers that side. Candidate medians are also grouped by register when a file stem contains a separate Low, Mid or High field delimited by underscores. A high score on an incorrectly identified effect still fails the listening protocol.

```powershell
.\.venv-research\Scripts\python.exe tests\voice_trials.py --out build\voice-lab\blind-ah --score PATH_TO_VOTES.json
```

## Batch tests

```powershell
.\voice-lab.cmd --batch
.\voice-lab.cmd --case growl --case striking
.\voice-lab.cmd --voice Sophie --controls 34 12 26 15 0 38
.\voice-lab.cmd --check
```

Controls are Rasp, Growl, Creaking, Rattle, Character and Auto, in integer percentages. Character is 0 for Melodic or 100 for Striking. Cases are `default`, `rasp`, `growl`, `creak`, `rattle`, `striking`, `mix` and `final`.

Each batch creates a new `build/voice-lab/<timestamp>` directory. Use `--out PATH` for a different new directory. Each case contains `raw.wav` (Float32 current output) and matched 24-bit WAVs. The shared `report.json` records controls, hashes, latencies, levels, pitch flags and changes from the baseline. Use `--check` only when expecting identical output. It fails on any changed sample or latency. Intentional DSP changes should use `--batch` and listening.

## Sweep and listen

Run `.\voice-lab.cmd --sweep` for both voices at 5% intervals. Each render isolates one control with Auto at zero. Rattle runs once per character. The new `build/voice-lab/sweep-*/` folder contains Float32 raw WAVs, a 24-bit `*-steps.wav` listening reel per texture, `run.json`, `screen.csv` and `stress.csv`. The reels repeat “Hold the line” from dry through 100% in ascending steps with full-phrase loudness matching. Use the raw files for measurements. Turn down playback before opening raw stress files.

For a faster check or an expanded headroom test run either command from the repo root.

```powershell
.\.venv-research\Scripts\python.exe tests\voice_sweep.py --effect growl --step 10
.\.venv-research\Scripts\python.exe tests\voice_sweep.py --hot --step 5
```

- `--stress` checks full intensity and twelve sudden 0–100% changes per voice and texture with the input scaled to a −3 dBFS sample peak. `--hot` applies that level to the whole sweep. The launcher includes `--stress`. A nonzero exit after writing the reports flags a sample at or above full scale, a 4× peak estimate at or above 0 dBTP or a block-size mismatch. Version 0.9.7 triggers the hot-input warning. Floating-point samples can exceed unity without being cut off.
- `block_delta` is the maximum absolute sample difference with variable blocks. An empty field means the case was skipped. `spikes` marks sharp impulses in the wet-minus-dry second difference above 0.01 and seven times the surrounding 2 ms RMS. Listen at the flagged times. This heuristic can miss clicks and does not measure aliasing.
- `within` measures pitch tracker agreement as on the page. `longest_ms` and `start_s` locate the longest disagreement. `delta_db` and `high_delta_db` measure the difference relative to dry RMS, respectively full band and high-passed at 8 kHz.

### 0.9.10 listening notes

**Historical composite scores.** The totals below have been withdrawn as estimates of authenticity. They combine technical and listening criteria at selected settings. They do not establish that the effect is identifiable or sounds like a human singer in solo.

Choose **natural** in the settings menu to isolate a texture. Switch between **1** (dry), **2** (0.9.9) and **3** (0.9.10). The **test** entries still recall the higher settings from 0.9.9. The 0–100% control range is unchanged.

I used the same five equally weighted listening criteria as for 0.9.9. These judgments apply to exposed melodic vocals at the settings shown. The digital artifacts column rates freedom from distracting clicks or digital breakup. The total is a listening judgment, independent of the pitch percentages.

| Texture | Setting | Authenticity | Melody | Dynamics | Digital artifacts | Musical use | Mean |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rasp | 55% | 9 | 10 | 9 | 9 | 9 | 9.2 |
| Growl | 50% | 8 | 10 | 9 | 9 | 9 | 9.0 |
| Creaking | 68% | 9 | 10 | 9 | 9 | 9 | 9.2 |
| Rattle | 50% Melodic or 40% Striking | 8 | 10 | 9 | 9 | 9 | 9.0 |

Rasp varies with the vowel and the pressure behind a note. Growl sits closer to the lead on “home”. Creaking catches the ends of words and remains subtle on connected syllables. Rattle changes from a soft flutter to a sharper rebound on sustained notes. At high settings Growl can still suggest an extra pulse and Striking can sound deliberately modulated. The private CVT examples have more extreme changes in vocal production. Different performances and a single listener limit conclusions about authenticity.

#### Development checks

I compared eight revisions. All four branches feed a shared pressure estimate. The model uses the energy and pitch of the signal, smoothed contact depth and three regions of the LPC envelope. The regions approximate vowel colour. The model does not measure anatomy or air pressure. Short delayed closures reshape the Creaking attack and release. Rattle excites two damped resonances. Growl groups consecutive vocal cycles with varying intervals. I discarded a fixed half-rate component and a stronger brightening pass. On the sustained Ah at full depth, two-period correlation dominated 7 of 245 windows for Growl and 18 for Striking in the final build. An earlier Growl trial had 46 such windows, and the brighter Striking trial had 29. The native tests now include the motion of the vowel bands, resonance decay, reset and the Growl octave check.

The last comparison used Reeve and Sophie plus four additional human EMVD takes (4 low, 7 mid, 18 high and 24 mid). I listened to matched excerpts in randomized A/B order at the higher settings and checked moderate settings against dry human recordings. I did not gather independent listener votes. With **natural** on Reeve and Sophie, dry and processed pitch estimates agreed within 50 cents on 99.70–100% of voiced frames. Among the four human recordings the range was 97.62–100%.

The high take exposed an issue with the 500 Hz analysis ceiling. At 70% Growl the longest disagreement was 170 ms near 11.92 s. On listening I heard the same note. Dry and processed spectra shared peaks near 489, 978 and 1467 Hz. At an 800 Hz ceiling the estimates agreed near 490 Hz on both sides. The page and reports retain the original 500 Hz method for comparisons.

#### Windows x64 verification

Both native CTest cases, 47 validator checks and the native and Pedalboard signal tests passed. At 48 kHz, latency stayed at 96 samples. The two 200-render sweeps, 20 stress cases with 120 abrupt changes and 32 hot combinations showed no clipped samples or flagged impulses. I heard no isolated clicks in the jump reels. Maximum estimated peaks were −0.82 dBTP on the hot sweep, −0.78 on stress tests and −0.77 on combinations. Fixed and variable block outputs agreed where checked.

ASIO4ALL v2 ran with silent output for 30 seconds per buffer size at 48 kHz. At 64 and 128 samples the longest VST3 calls took 71.4 and 183.4 µs respectively. No xruns or process or callback overruns were reported. Three callback gaps at 64 frames and one at 128 exceeded two block periods. This check covers the local test host. Cubase still has 0.9.7 installed.

### 0.9.9 listening notes

Choose **Blend · 0.9.9** and switch between **2** (0.9.8) and **3** (0.9.9). The same settings as in the table below make a useful starting point. On “home” I hear more of the flutter in the bright edge of the vowel and less of a second beat underneath. On “line” I prefer Melodic for long notes and Striking for accents. Creaking catches and releases less regularly. On soft, low phrases the difference can be hard to hear. Solo Rasp and Growl retain their 0.9.8 sound.

#### Design and listening

[Aaen et al.](https://pubmed.ncbi.nlm.nih.gov/34972633/) found effect-specific spectral changes in 32 trained singers. In a [high-speed example from CVI](https://completevocalinstitute.com/high-speed-video-of-distortion-rattle/), the vocal folds keep vibrating periodically during a combination of effects. I used this as a reason to separate the movement of the upper harmonics from the low pulse. [Keating et al.](https://pages.ucsd.edu/~mgarellek/files/Keating_etal_2015_ICPhS.pdf) describe several patterns of creaky voice in speech. They inspired the irregular grouping of pulses here. The exact bands, grouping and gains are listening choices for this plug-in.

- The two private Rattle examples had more 30–100 Hz envelope motion at 2–3.8 kHz than at 100–650 Hz. I compared the Hilbert envelopes at 1 kHz in 200 ms Hann windows with a 25 ms hop. For each window I divided the RMS of the modulation band by the mean envelope, then took the median. On “home” (5.51–6.45 s) at 100% Striking, upper motion rose from 0.232 to 0.306 for Reeve and 0.164 to 0.252 for Sophie. Low motion fell from 0.047 to 0.034 and 0.066 to 0.043 respectively. The performances differ. These figures describe a change in modulation. Authenticity is a listening judgment.
- With Creaking at 100% on mid14, the longest dry/wet pitch disagreement decreased from 280 to 10 ms and agreement improved from 96.14% to 99.74%. On the held Ah with all controls at full depth and Auto off, the two-period correlation test favored a lower octave in 38 of 245 windows. Praat followed the lead throughout. I heard a discernible buzz on long notes with all layers at maximum and would use the Blend levels for a melodic vocal.
- After tuning on six human inputs and both synthetic voices, I compared another six EMVD singers in three registers. I listened to matched excerpts in randomized A/B order for Creaking, both Rattle characters and a mix. Across those six full takes, dry/wet pitch agreement was at least 99.30% for Striking and 99.62% for Melodic at full strength. Some individual scores decreased. The mixed take from singer 12 still showed a 270 ms disagreement near 7.82 s. The dominant partials matched between versions of the signal and I heard no octave jump. I treat that flag as a likely tracker error.

#### Windows x64 checks

At 48 kHz, latency remained 96 samples. The native VST3 passed 200 normal and 200 hot single-control renders, 20 stress cases with 120 abrupt changes, and 32 hot combinations across eight inputs. No isolated spikes or clipped samples were detected. I heard no isolated clicks in the changed effects. Maximum estimated peaks were −0.92 dBTP for the hot sweep and −0.78 dBTP for the combinations. Fixed and variable block results agreed where checked. Native CTest, the SDK and Pedalboard signal tests and all 47 validator checks passed.

A timer-paced 64-frame run finished 63 of 30,000 blocks late, with 58 late starts and zero process overruns. I then ran 30 seconds per buffer size through ASIO4ALL v2 with silent output and repeated each test without the plug-in. Neither run reported xruns or process or callback overruns. The longest VST3 call was 162.1 µs at 64 frames and 238.4 µs at 128. Callback gaps longer than two block periods occurred both with the plug-in (15 and 3) and in the control (9 and 2). The runs do not establish the cause of the gaps or guarantee uninterrupted playback in Cubase.

### 0.9.8 listening notes

The following Blend settings were chosen on 0.9.8 and retained in 0.9.9. The **test** entries isolate each texture near the top of the range I would use on these voices. These are audition values, with the full 0–100% range still available. The **limit** entries reproduce the earlier 0.9.7 listening settings.

| Voice | Rasp | Growl | Creaking | Melodic | Striking | Blend in control order |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Reeve | 75 | 80 | 85 | 90 | 75 | 58 41 68 43 0 26 |
| Sophie | 65 | 70 | 80 | 85 | 65 | 49 32 55 35 0 22 |

- On “line” and “home”, Growl follows the lead more closely. At full Growl, Praat agreed with the dry pitch within 50 cents on 99.85% of Reeve's voiced frames and 99.40% of Sophie's, up from 88.08% and 85.27%. The pulse is quieter at high pitches, so part of the improvement comes from reducing its level.
- Rasp adds a grainier attack on “burn”. Creaking catches releases as well as vowel onsets. It can sound exaggerated at full strength on an already uneven release. On the mid14 human take, the tracker followed a lower octave for 280 ms near 8.43 s. Much of that interval was already dry. At 80% the longest mismatch was 10 ms.
- Melodic leaves more room for the vowel. Striking has a stronger upper edge and can still sound deliberate on a long, steady note. Listen on sustained notes and unaccompanied phrases. The private CVT examples are different performances. I hear the combination as credible melodic grit at moderate levels. These comparisons cannot establish how the same singer would sound with natural distortion.

The local Windows x64 VST3 ran at 48 kHz with 96 samples of compensated latency. The two dry phrases and copies scaled to a −3 dBFS sample peak each went through 200 isolated settings. No isolated impulse was flagged. The highest 4× peak estimate on the hot sweep was −0.93 dBTP, down from +2.11 dBTP. The highest on 32 additional stacked cases across eight inputs was −0.83 dBTP. Leave headroom for dry peaks and intersample peaks. The peak control only softens additions to the dry signal.

The 120 abrupt changes produced no audible isolated clicks. Fixed and variable block renders agreed on the checked cases. Legacy state produced identical samples to 0.9.7 at 0, 35, 70 and 100% on both voices. A local unpaced 64-frame benchmark exceeded the block budget 35 times under concurrent rendering. Three isolated reruns of 7,500 blocks each stayed within budget. A real-time ASIO run remains open for this build.

### 0.9.7 listening notes

Choose a **limit** setting on the page to audition the following upper working values. They are listening judgments for exposed melodic vocals. They depend on register and delivery. Keep extra headroom for combinations.

| Texture | Reeve | Sophie | What to listen for |
| --- | ---: | ---: | --- |
| Rasp | 70% | 55% | Higher settings leave a sustained fuzzy edge on “burn” and “tonight”. |
| Growl | 55% | 40% | A lower pulse competes with the lead on “line” and “home”. |
| Creaking | 100% | 100% | Even at full strength the onset stays subtle. |
| Rattle, Melodic | 70% | 70% | Listen for an even flutter on the sustained vowel in “home”. |
| Rattle, Striking | 50% | 40% | Short accents work better than sustained mechanical chatter. |

With −3 dBFS input peaks the first measured overshoots in 5% steps occurred at 45% Growl on Reeve, 60% Growl on Sophie, 80% Striking on Reeve and 100% Rasp on both voices. The original, quieter prints had headroom throughout. No isolated clicks stood out during the jump test. Compare the synthetic results with private sung references before changing the DSP.

## Local files

Keep `local/omnivocal/` outside version control and release packages. This PC holds nine-second Reeve and Sophie prints from Omnivocal Pro, the x64 SDK test host, Cubase renders and a SHA-256 manifest. The manifest's optional `bundle` field points to the pinned 0.9.10 VST3. Without that field the lab uses the archived `throat-riot.vst3` in the fixture root, where the 0.9.7 baseline is archived on this PC. The test voices are synthetic. For a human listening check, use the [separate protocol](../CONTRIBUTING.md#listening).

The lab expects this private fixture directory. Back it up separately from disposable build outputs. On another machine provide the local files, a matching host and bundle, and install the dependencies in `research/requirements-analysis.txt` plus `praat-parselmouth==0.4.7`. Run `python tests/voice_lab.py --bundle PATH --host PATH` for other native builds. Use a matching architecture. The Windows launcher defaults to `.venv-research` and `build/win/bin/whisky-and-cigars.vst3`. The build shortcut expects that existing CMake tree and either the local compiler wrapper or a developer shell.
