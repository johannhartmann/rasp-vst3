# Shipping Rasp as an open-source VST3

Decision proposal for [4d936c8](https://github.com/johannhartmann/rasp-vst3/commit/4d936c8b85393b4abeffb0931939aefc53370f14). This document proposes changes. It grants no license and makes no new platform support claims.

**Keep C++17, CMake, DPF and GitHub Actions.** Release a single universal macOS package and a single multi-architecture Windows package. Keep development builds separate by architecture. First close the Windows Arm64EC test gap, then port the approved sound to the same portable DSP core.

## What already works

I checked [the push run and its three jobs](https://github.com/johannhartmann/rasp-vst3/actions/runs/52819318152) as well as the [workflow](../.github/workflows/build.yml). All three produced ZIP artifacts. These results cover the **0.2.0 single-control C++ plug-in**. The newer Rasp, Growl, Creaking and Rattle listening models run offline in Python.

| Existing job | CTest and Steinberg validator | Signal tests through the VST3 |
|---|---|---|
| macOS arm64 | Pass | Pass |
| Windows x64 | Pass | Pass |
| Windows ARM64 classic | Pass | Skipped by workflow |

On Windows the workflow checks the PE architecture of both module and validator. On macOS it checks the module with `lipo` and verifies the ad hoc signature. The Python Windows test opens the inner binary directly, so it cannot establish which module a DAW selects from a combined package. No Cubase compatibility claim follows from a validator pass.

## Open-source policy

1. **Recommend MIT for code controlled by the project**, subject to the rights holders' approval. This permits proprietary forks as well as open-source reuse. If keeping distributed modifications open is a priority, decide on a copyleft license before the first grant. The public repository currently lacks a root license and [the plug-in metadata](../src/DistrhoPluginInfo.h) says `Prototype`. Once approved, add a root `LICENSE`, set the plug-in license string, state scope in the README and include the license in the binary packages. See [GitHub on licensing](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) and the [OSI MIT text](https://opensource.org/license/mit).
2. Keep the existing [DPF notice](../plugin/DPF-LICENSE.txt). Audit the exact [DPF revision](https://github.com/DISTRHO/DPF/tree/b2db699be0a10fb06690313ac5e097bfb4fe5d66) and preserve applicable notices including those in the [travesty headers](https://github.com/DISTRHO/DPF/blob/b2db699be0a10fb06690313ac5e097bfb4fe5d66/distrho/src/travesty/base.h). DPF uses ISC. Rasp builds its VST3 adapter from DPF. Steinberg's SDK builds the separate CI validator. The [current VST SDK is MIT licensed](https://www.steinberg.net/developers/vstsdk/), with separate trademark rules. Include applicable notices for any SDK components actually redistributed. Leave the logo out of the first release.
3. Keep software and audio rights separate. Preserve the [example credits](../examples/README.md) and [reference provenance](references/README.md). List exceptions for third-party data, recordings and derived media. Ship no research audio in the plug-in. Keep CVT and EMVD inputs local and make audition tests optional for contributors. Run CI without fetching third-party music.
4. Pin dependencies by commit, document the two adapter patches in [CMake](../CMakeLists.txt), and fail configure if the expected text no longer matches. Give contributors an offline route using `FETCHCONTENT_SOURCE_DIR_DPF` with that exact revision. Record compiler, SDK, CMake, runner image and dependency revisions for each release.

## Architecture and host coverage

All paths below are relative to `Rasp.vst3/Contents/`. The target is determined by the process hosting the module. [Steinberg's format and compatibility matrix](https://steinbergmedia.github.io/vst3_dev_portal/pages/Technical%2BDocumentation/Locations%2BFormat/Plugin%2BFormat.html) and [Microsoft's guidance for audio developers](https://devblogs.microsoft.com/windows-music-dev/load-x64-plug-ins-like-vsts-from-your-arm-code-using-arm64ec/) explain the distinctions.

| Host | Payload | Plan |
|---|---|---|
| Native Apple Silicon and Intel macOS | `MacOS/Rasp`, Mach-O arm64 + x86_64 | Add Intel to the existing Apple Silicon build. Validate both slices. |
| Windows Intel/AMD 64-bit | `x86_64-win/Rasp.vst3` | Keep x64. This is the default interpretation of “Windows x86” for modern DAWs. |
| Windows 11 Arm, Arm64EC host such as Cubase | `arm64ec-win/Rasp.vst3` | Add a native Arm64EC build. Retain the x64 module as a compatibility fallback. |
| Windows Arm, classic ARM64 host | `arm64-win/Rasp.vst3` | Keep the working classic ARM64 build. |
| Windows Intel 32-bit host, if required | `x86-win/Rasp.vst3` | Separate legacy build, Win32 toolchain and 32-bit validator/host. The current project rejects this target. |

[Steinberg describes Cubase on Windows Arm](https://helpcenter.steinberg.de/hc/en-us/articles/21829527504530-About-Steinberg-products-for-Windows-on-Arm) as using Arm64EC. Classic ARM64 DLLs cannot load in that process. An x64 DLL may run under emulation. [Microsoft's Arm64EC documentation](https://learn.microsoft.com/en-us/windows/arm/arm64ec) covers the ABI and PE markers. A successful scan with the x64 module present can therefore hide missing native support.

**Why keep two Arm modules initially?** Steinberg recommends Arm64X for combined coverage. A genuine [Arm64X build](https://learn.microsoft.com/en-us/windows/arm/arm64x-build) requires both Arm ABIs and a special link. The [Steinberg reference loader](https://github.com/steinbergmedia/vst3_public_sdk/blob/master/source/vst/hosting/module_win32.cpp) also has architecture-dependent fallback paths. Separate modules allow us to retain the tested classic binary and prove EC compatibility independently. Consider `arm64x-win` only after verifying discovery and execution in both host families. Never relabel a single-ABI DLL as Arm64X.

### CMake work

- **macOS** — test `-DCMAKE_OSX_ARCHITECTURES="arm64;x86_64"` with Ninja and keep the current 11.0 deployment target provisionally. Check that the selected SDK, actual load commands and dependencies permit that minimum before advertising it. Verify with `lipo -verify_arch arm64 x86_64`, inspect dependencies with `otool -L`, then test the exact combined bundle in both native hosts. See [Apple universal binaries](https://developer.apple.com/documentation/apple-silicon/building-a-universal-macos-binary) and [CMake architectures](https://cmake.org/cmake/help/latest/variable/CMAKE_OSX_ARCHITECTURES.html).
- **Windows** — use isolated build trees with explicit MSVC targets, an installed Windows 11 SDK and the ARM64/EC tools. Use the [Microsoft Arm64EC CMake configuration](https://learn.microsoft.com/en-us/windows/arm/arm64ec-build) and verify the compiler defines `_M_ARM64EC` for the EC target. Prefer an explicit checked target over inferring the ABI from the runner CPU. For legacy Intel, [CMake's VS generator](https://cmake.org/cmake/help/latest/generator/Visual%20Studio%2017%202022.html) uses `-A Win32`. Require PE machine 014C and a 32-bit host if that build is enabled.
- **DPF trap** — the [pinned helper](https://github.com/DISTRHO/DPF/blob/b2db699be0a10fb06690313ac5e097bfb4fe5d66/cmake/DPF-plugin.cmake) maps an architecture ID of `ARM64EC` to `arm64x`. Set `DPF_VST3_ARCHITECTURE=arm64ec` before `dpf_add_plugin` for a true EC build. Extend Rasp's own Windows mapping and both output-directory properties to agree. A directory override alone cannot change machine code.
- **PE verification** — keep the x64 8664 and classic ARM64 AA64 checks. For EC, inspect the linked module and host with `link /dump /headers` for x64 **and** hybrid ARM64X metadata. The 8664 machine field alone does not distinguish EC from x64. A641 describes intermediate EC objects. Test an EC-only package first, then the merged bundle, recording the loaded absolute module path in each process.
- Generate one shared version from CMake for the C++ version, Info.plist and release tag. Preserve the published plug-in identity across all targets. If generating [optional moduleinfo.json](https://steinbergmedia.github.io/vst3_dev_portal/pages/Technical%2BDocumentation/VST%2BModule%2BArchitecture/ModuleInfo-JSON.html), compare class IDs and metadata across architectures and put the validated file in `Contents/Resources` before signing.

## Port the approved sound without breaking sessions

The [offline gesture model](phrase_motion.py) uses the end of a phrase, recording-wide statistics and forward/backward filtering. The [new Rattle model](rattle_motion.py) also uses future samples. A direct translation into an audio callback would change the latency or stall processing.

1. Keep the [single-control 0.2.0 state](../src/RaspPlugin.cpp) recoverable. Capture a real project and parameter IDs before refactoring. Retain brand and unique IDs, mono buses, the existing `rasp` parameter, 0–100% range and 35% default. Use a legacy processing path for old states. Append controls with stable IDs and neutral defaults. Verify migration from actual saved projects, including old automation and missing parameters.
2. Keep DPF as a thin adapter around a portable DSP library. Replace whole-take analysis with causal filters, running level estimates, voiced-onset detection and a bounded delay line. Begin with independent manual Rasp and Growl, then optional Creaking and melodic Rattle. Treat automatic phrase placement as a separate feature. Compare fixed lookahead budgets by ear and report the exact sample delay to the host. A live insert cannot know the future length of a note.
3. Allocate in `prepare`, reset predictably, smooth parameters and keep callback work bounded. No disk I/O, locks, heap allocations or Python runtime in processing. Keep a portable scalar path until profiling justifies SIMD. Compare native results with tolerances, plus a level-matched human listening test against the approved offline examples. Test any creative differences explicitly.

## Build, test and release

- On pull requests run the existing three jobs plus Intel macOS and Arm64EC. [GitHub's runner table](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) lists Apple Silicon, Intel macOS, Windows x64 and Windows Arm runners. Pin appropriate labels and verify installed compilers. Keep signing credentials outside pull-request jobs.
- Add a small C++ VST3 render host using the pinned Steinberg hosting sources. Reuse [the existing signal checks](../tests/check_vst.py) by analysing its exported samples. This closes the missing Windows ARM64 plug-in render test independently of Python hosting-wheel availability. Run native CTest and validator plus sample-rate, latency, silence, automation, block-size and saved-state tests through the actual module. Keep human singing as the test for naturalness.
- On a protected release tag build once per target, assemble the Windows package with one common Resources folder and all tested module folders, and verify the macOS universal bundle. Run the final packages in matching hosts. Include Cubase on Apple Silicon, Windows x64 and Windows 11 Arm with logged module paths, plus a classic ARM64 host. Exercise scan, insert, playback, automation, save/reopen, offline bounce, upgrade and removal. Test on clean systems without development runtimes installed.
- **macOS** — sign the completed plug-in using Developer ID Application, hardened runtime and timestamp. Package with Developer ID Installer, notarize the signed PKG with `notarytool`, staple and verify the package. Test installation after a browser download on a separate Mac. See [Apple certificates](https://developer.apple.com/help/account/certificates/create-developer-id-certificates), [notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) and [membership cost](https://developer.apple.com/programs/whats-included/).
- **Windows** — Authenticode-sign and timestamp each inner PE and any installer using [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool). Verify each signature and inspect runtime dependencies. A ZIP of the combined bundle is sufficient initially. Consider [SignPath Foundation](https://signpath.org/) for open-source signing, subject to acceptance. Use [Steinberg's install locations](https://steinbergmedia.github.io/vst3_dev_portal/pages/Technical%2BDocumentation/Locations%2BFormat/Plugin%2BLocations.html).
- Publish `Rasp-<version>-macOS-universal.pkg`, `Rasp-<version>-Windows.zip`, matching source, license notices, SHA-256 sums, the tested host matrix and [GitHub build attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations). Clearly distinguish signed releases from development ZIPs.
