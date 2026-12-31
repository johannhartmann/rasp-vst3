# Rasp 0.9.5 code review

Scope includes the tracked and untracked project files in the local 0.9.4 working tree. This covers the shipping DSP, DPF integration, UI, project state, packaging, CI, SDK test host, signal tests and offline research tools. Generated build trees, external dependencies and private recordings are outside the source review.

## Findings and changes

| Priority | Finding | Change and verification |
|---|---|---|
| High | [Motion](src/dsp/Motion.h) ran three synthesis lattices, variable delays and both Rattle resonators even for a single effect. [RaspDSP](src/RaspDSP.h) updated legacy random closures in the independent engine and interpolated empty wet history. | Let unused filters sleep after smoothing reaches zero. Keep the shared phase, noise sequence, envelope and pitch tracker live. Growl still needs the Rasp residual. Drain the FIR history before skipping it. See the paired test below. |
| High | [Preset parsing](src/Presets.h) rejected CRLF headers on macOS and accepted numbers with trailing garbage. The editor checked for a vacant name and then opened the final file for truncation. | Accept both line endings, reject malformed fields before committing any values, and test both cases in [modern.cpp](tests/modern.cpp). [Save](src/RaspUI.cpp) writes privately and publishes a complete file with an exclusive hard link. This requires a filesystem that supports hard links. On failure it reports a save error. |
| High | [Windows packaging](scripts/package.py) could stamp a current ZIP name on an old module. Checking the resource directory and machine type alone missed a stale build with identical assets. | Embed [Windows version information](plugin/version.rc.in). Check every module before signing and again after signing. The [package tests](tests/check_package.py) require rejection of a different version. The version check does not establish a common source commit. Release CI must still use the same revision. |
| Medium | [The SDK host](tests/host/main.cpp) rendered each normal invocation twice, replacing the first audio and state without comparing them. | Render once by default. [Signal tests](tests/check_vst.py) compare repeat runs explicitly, including saved state. They also compare one sample per block with a 1,024-sample block carrying changes to all seven parameters at every sample. |
| Medium | [Editor](src/RaspUI.cpp) startup probed 128 possible preset paths and read a large JPEG through a growing vector. Tiny input changes triggered a repaint even with the same LEDs lit. | Enumerate the preset directory once, read the bounded image into one sized buffer, coalesce meter changes to visible steps, avoid redundant parameter gestures, and show bypass fade on the modulation arcs. No UI speedup is claimed without frame timing. |
| Medium | [Windows PE checks](scripts/check_pe.py) reimplemented section mapping and export, import and load configuration traversal. | Use the pinned pefile reader for file structure. Keep project policy for architecture, hybrid metadata, exports and runtime dependencies. The Python dependency is confined to development and packaging. |
| Medium | [CMake](CMakeLists.txt) silently accepted a missing DPF queue patch. The [variant builds](tests/variants/CMakeLists.txt) could use stale generated headers. | Check both queue patch sites, track source headers for reconfiguration, and scale the experiment's pitch snapshot with its larger history. |
| Low | The listening tools duplicated effect settings and regenerated their index on every take. | Share [one control table](tests/listen_page.py), generate the index once and map historical blind assignments by their control vectors. Retain the original recording hashes. |

## Paired performance test

Windows x64, MSVC 19.44, C++17, /O2, /MT. A local harness compiled both DSP revisions into one process. It processed ten consecutive two-second segments of the same mono 48 kHz vocal input, alternating which engine ran first. Each segment starts from a reset. The counter is QueryThreadCycleTime per input sample. The percentage is the median of the ten paired ratios. The two cycle columns are independent medians. These figures exclude the VST3 wrapper and UI.

| Controls | 0.9.4 cycles/sample | 0.9.5 cycles/sample | Change |
|---|---:|---:|---:|
| All textures off | 1,377 | 754 | −45% |
| Rasp 35% | 1,428 | 960 | −32% |
| Growl 60% | 1,416 | 1,083 | −23% |
| Rattle 80%, Melodic | 1,390 | 1,163 | −16% |
| All controls at maximum | 1,425 | 1,393 | −1% |

All five constant settings matched sample for sample in that run. Treat the all-on result as effectively unchanged. A first, separate-process measurement was affected by large timing variation. The paired run provides the more useful comparison.

A separate stress case switched all textures between zero and maximum every 250 ms. After a filter sleeps, it starts again with cleared state. The largest absolute sample difference from 0.9.4 was 0.013075 and the largest two-second RMS difference was 0.000443. This is a deliberate CPU and history trade-off. Verify perceived transitions in a level-matched listening session before release.

## What stays in place

- The compatibility engine preserves the Rasp 0.2 parameter curve and state contract. The original host-facing parameter IDs and storage keys remain stable. Scripts that address the Auto control by its display name need the English name.
- Host bypass keeps the engine warm for a smooth return. The all-off timing above is for zero texture controls. Hosts that suspend processing during bypass control that behavior themselves.
- The [queue merge](src/Automation.inc) still processes distinct sample offsets separately. Grouping points into coarser blocks would change automation timing. The fixed-size cursor table keeps memory bounded.
- The [state decoder](src/StateReader.h) validates the versioned and legacy DPF records before application. The DPF patches are specific to the pinned adapter. Recheck them when updating DPF.
- The offline experiments are separate reference implementations. Reusing the live processor as its own reference would weaken regression tests.

## Validation


- The combined unsigned Windows ZIP contains x64, ARM64 and Arm64EC. The three modules passed PE, hybrid flag, import, export, version and resource checks. The ZIP digest is `79ed0f0c40543a1b3c61eb4b73809426ba761aa6b9a610012e99d4a7aadef770`.
- Windows x64 passed 2/2 CTests and 47/47 Steinberg validator tests. Native signal tests include project restore, legacy processing, changing block sizes and dense automation. The editor lifecycle test checks both legacy and modern views.
- [Six-control automation](tests/compare_automation.py) on the nine private vocal takes produced exactly the same 6,837,648 Float32 samples after latency compensation in 0.9.4 and 0.9.5. Input SHA-256 was `fd6951df905aad45ea713eaa8d8adf23c2fb52b21ead87d08fe3d775750ebbda`.
- All 72 PCM24 plug-in renders from 12 historical blind trials matched exactly. The five [offline reference checks](research/render.py) reproduced the committed samples with zero PCM16 differences. The speech-free examples retain their original sung PCM. The comparison script now measures the dry take only once.
- Three signing simulations passed. Isolated installation checks covered a fresh install, an unrequested overwrite, update, rollback, removal, system installation and duplicate detection. No signing account was used.
- The timed and ASIO hosts now share their queue generator. The SDK host reuses queue objects and normally releases the controller first. The lifetime test keeps both orders available. Pedalboard still emits DPF warnings about releasing the component before all its interfaces. The signal suite completes with those warnings. This review does not establish leak-free behavior in every external host.
- The Windows Arm modules were cross-compiled. Native Arm, macOS, Cubase and sustained ASIO runs on 0.9.5 remain unverified. Earlier [Windows measurements](WINDOWS.md) describe their own versions. No fresh subjective listening verdict or signed release is claimed.
