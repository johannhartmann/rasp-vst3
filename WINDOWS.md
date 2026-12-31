# Windows test bench 0.9.4

## Pitch analysis in 0.9.4

At 0.9.3, the analysis blocks claimed about 75 us in the normal ASIO run with 64 samples in the median, the remaining active blocks about 28 us. Three of the six exceedances fell on analysis blocks. The test mapped the blocks based on the analysis grid and the quiet breaks. The analysis alone does not explain the exceedances.

In a separate comparison on Windows x64, the new variant processes 16 time delays in parallel. On 106,838 blocks to 64 samples of the nine vocal takes, both variants provided byte-identical float files with six automated controllers. The P95 values of the previous version were in three runs between 202,937 and 238,255 thread cycles, those of the new ones between 105,112 and 116,604. The values are derived from the isolated DSP experiment, without ASIO and without VST3 adapter. The ASIO results listed below refer to the specified version.

A second attempt concerns decaying filter states in digital silence. In the new x64 path, only undercurrent computing results are temporarily set to zero. The isolated experiment gave a maximum of 3.8×10⁻³⁸ absolute difference compared with 0.9.3. The test checks the unchanged old mode, the restoration of the hostflags and the bit-accurate dry passage for the smallest positive float.

### Package and signal testing 0.9.4

The installed unsigned package from `build/tri094b` has SHA-256 `4a8df1fd945655a8a1c0abaf0c595e78616854c0d4cba31dec682bb16989eb59`. The first attempt under `build/tri094` contained only the modified pitch analysis. The following results relate to the package with both optimizations.

| Module 0.9.4 | SHA-256 |
|---|---|
| x86_64-win | `a04920a4c842439263430f2672d8e8d3e2423b278258216ff0c8b9da3cd2ecf2` |
| arm64-win | `90798e9941d4b9d41e0b98e6b55e97c002175af45dd11444a23141a8e8d12b56` |
| arm64ec-win | `a5ad19517b28dfe1dc1b4b7e4c7b9ab1b7b405571a476b49964ef17b83abbafe` |

The native x64 host and pedalboard passed the tests at 44.1, 48 and 96 kHz. The tests for the editor, both CTests, the drive of the original module 0.2.0 and the 1,024 automation points also passed. 47/47 Steinberg tests passed both before and after installation. When unloaded, the DPF message on the order of release remains visible. The two Arm modules were compiled on the x64 computer and structurally tested.

With 6,837,648 samples from the nine local vocal takes, all six parameters in the 64-sample grid and the complete latency correction, a total of 15,322 float32 values changed by a maximum of 3.792 × 10⁻³⁸ compared to 0.9.3. The 72 plug-in pages of the level-adjusted comparison with twelve vocal takes remained the same in 24 bits. Local reports under `build/ride094.json` and `build/recheck094b.json`.

### Cubase 16 with 0.9.4

Before installation, the current project status was `Rasp Test-05.cpr` secured. The installer secured the previous bundle 0.9.3. All 13 installed files matched the unpacked ZIP. After restart and loading of `Rasp Test.cpr` The Cubase process contained exactly one Rasp module with the x64 checksum specified above. The old temporary test tones in the pool were skipped in the search. The chanted Ah recording was available.

The editor could be enlarged from about 544 × 306 to 944 × 531 visible pixels via the size toucher. Slot 1 was active, Rasp on 35%, the other controller on zero, rattle character Melodic. The exports `build/cubase/tri093.wav` and `build/cubase/tri094.wav` are sample identical at 48 kHz across all 132,000 stereo frames. The test report in the ZIP was created before the final host test.

### ASIO with the installed 0.9.4

Both runs used ASIO4ALL v2 with 48 kHz, the normal processor mask and all six controllers. Cubase was closed. The same vocal input as 0.9.3 ran in the test host. The physical exit received silence. The driver reported zero misfires in both runs. Both overall tests ended due to deadline violations with error status.

| Samples | Blocks | Median μs | P99 μs | P99,9 μs | Maximum μs | VST3 over time | Callback over time |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 64 | 450.000 | 40,5 | 95,8 | 147,2 | 3.434,9 | 23 | 33 |
| 128 | 225.000 | 56,1 | 118,2 | 196,5 | 1.972,4 | 0 | 1 |

With 64 samples, the 23 critical blocks remained below 90 μs in the full replay without a device. With 128 samples, the complete callback of block 136.517 required a total of 2,734.6 μs on a budget of 2,666.7 μs. Of these, 1.972.4 μs were attributable to Rasp, in the replay it was 26.8 μs. The two runs contained 1,820 and 79 intervals over two block periods, respectively. The trials with different versions took place at different times under different computer loads. The improvement of the P99 is not proof of reliable real-time playback. The reports are available locally `build/report094-64.json` and `build/report094-128.json`.

### Control measurement without VST3 and repetition with 64 samples

The test host opened ASIO4ALL v2 twice at 48 kHz with 64 samples. In both runs, the driver reported 512 samples as the preferred size and 8.75 ms initial latency. The host checked the actual size in each callback. Cubase was reopened. Both runs used all eight logical processors, the same nine vocal takes and six automation values per block. In the first run, no plug-in was loaded in the test host. Instead, he performed 192 consecutive multiplications with addition per sample. The second run used the installed x64 module 0.9.4. Both of them were silent.

| Test | Blocks | Median μs | P99 μs | P99,9 μs | Maximum μs | Maximum incl. Callback μs | Overruns | Reported misfires |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Control invoice | 450.000 | 39,5 | 61,5 | 103,1 | 1.614,5 | 1.640,3 | 1 | 0 |
| Rasp 0.9.4 | 450.000 | 24,7 | 76,5 | 107,8 | 614,3 | 622,8 | 0 | 0 |

The Rasp run passed the ten-minute test in 600.004 seconds. Also including the timekeeping and preparation in the test host, each callback remained under 1,333.33 μs. The check missed the deadline at block 296.752. It took a total of 600,002 seconds. The joint command sequence therefore reported an error. The CSV evaluations are separate and retain the respective error status. There were 327 and 305 intervals over two block periods. The longest distances were 10.519 and 12.287 ms.

The check shows that deadlines on this system also occur without loaded VST3. The load profiles are different and the measurements took place one after the other. They do not allow for a clear allocation of the previous exceedances. Reliable playback with 64 samples is still open. For your own sample, a start with at least 128 samples is recommended on this computer. The reports are locally available `build/summary094-control.json` and `build/summary094-vst3.json`.

## Windows Test Stand 0.9.3

## Editor changes

0.9.3 adds its own size handle at the bottom right. In the native x64 test host, the current and the old view provide the requested dimensions after a size change to 800, 1,088 and 1,440 pixels. The size test limits 544 × 306 to at least 800 × 450 in a ratio of 16:9. Audio and state remained the same when opening, scaling and closing. Both DSP tests were passed.

| Module 0.9.3 | SHA-256 |
|---|---|
| x86_64-win | `1416eab38b5c69b92c7c79adadc5eef9fa00be1f50e22d80ac77cdeeccabd878` |
| arm64-win | `ab5d97fc5fea4a520b2bb5e68cfe2c8c92fadf65fe45852e3dbe0492b055fd3d` |
| arm64ec-win | `1dffe1ec78b0211c8f6425e689bff23f7dcb9b56bc66da888fc0fcf68e7ecaae` |

Tested on Windows 11 x64 on an Intel Core i7-1165G7. Visual Studio 2022 Build Tools, MSVC 19.44.35223, Windows SDK 10.0.26100.0, CMake 3.31.6. DPF b2db699be0a10fb06690313ac5e097bfb4fe5d66. Test host and validator with Steinberg SDK 3cdf9ca5d1f5b1b21e0a86832aa4abe55607bd96. Additional Host Pedalboard 0.9.26.

### Package and Cubase test 0.9.3

The combined Windows ZIP has SHA-256 `995bdea57c896923e2e67fd029a2443e5430ffa2d363cecf01bda9da700de0ef`. After unpacking, the validator confirmed 47 of 47 tests. The native x64 host and pedalboard passed the signal tests at 44.1, 48 and 96 kHz. The stored 0.2.0 ride and the test with 1,024 automation points remained byte-like with the old version.

Before installation, the Cubase project stand was `Rasp Test-04.cpr` secured. The installation script from the ZIP saved the previous version 0.9.2. After the restart, Cubase 16 loaded the x64 file mentioned above. The grip on the lower right rim increased the visible control area from about 544 × 306 to 944 × 531 pixels in the screen view. The display in Cubase may differ from the dimensions requested from the host. At 35% Rasp and the remaining shares at zero, all 132,000 stereo frames of the subsequent export were identical to 0.9.2. The report in the ZIP was created before installation.

All 13 installed files matched the unpacked ZIP. With `tests/recheck_listening.py` All twelve vocal recordings were rendered again by the contained x64 plug-in. After identical level matching and 24-bit quantization, all 72 results matched with the plug-in pages. `build/listen092` Consensus. The local proof is in `build/recheck093.json`. The concealed assignment thus remains valid.

### ASIO with the installed 0.9.3

ASIO4ALL v2, 48 kHz, nine vocal takes, six simultaneously automated parameters and ten minutes per run. The driver callbacks each comprised exactly the required block size. The test host calculated the singing signal and only output silence. The measurement does not capture analogue reproduction. The time values in the table refer to the VST3 call. The last column counts deadline overruns in the entire callback, including the VST3 call.

| Samples | Logical processors | Blocks | Median μs | P99 μs | P99,9 μs | Maximum μs | VST3 over time | Callback over time |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 64 | 1–7 | 450.000 | 35,0 | 127,6 | 183,4 | 3.271,8 | 11 | 12 |
| 64 | 0–7 | 450.000 | 32,2 | 132,0 | 205,3 | 3.546,8 | 6 | 6 |
| 128 | 0–7 | 225.000 | 64,0 | 176,0 | 262,6 | 1.640,2 | 0 | 0 |

**Recommendation for this computer** is a 128 sample start at 48 kHz. In 600,003 s, all 225,000 views remained below 2,666,67 μs. The driver reported zero misfires and 10.083 ms output latency. 43 intervals between calls exceeded two block periods, a maximum of 13.137 ms. The complete comparison with the replay is below `build/report093-128.json`. The buffer size does not change the 96 samples of latency reported by the plug-in. The 64-sample acceptance from the concept remains open.

In the previous run with the combined package 0.9.2, 20,216 of 450,000 blocks started on CPU 0. Among them were 24 out of 28 calls over 500 μs and all three deadline violations. Therefore, the first run with 0.9.3 CPU 0 excluded only in the test host. The second used the normal processor mask. The settings of Cubase, Windows and the plug-in remained unchanged.

Both runs with 64 samples missed the target of zero overruns at 1,333.33 μs budget. The driver reported zero misfires and 8.75 ms initial latency. The number of callback intervals over two block periods was 4,669 and 364 respectively, the maxima 18.008 and 12.294 ms respectively. The reported preferred size changed from 256 to 512 samples. The computer load was also not controlled. The comparison does not justify a recommendation for excluding a processor.

In the normal run, the six exceedances were distributed among six different processors. In the replay without a device with identical input, history and automation, these six blocks required 13.7 to 73.5 μs. The eleven slow VST3 blocks of the first run needed 14.1 to 101.1 μs there. None of the 17 positions were noticeable in both ASIO runs. The cause remains open. Local reports under `build/report093-exclude0.json` and `build/report093-normal.json`.

### Internal signature sample

With PowerShell, separate copies of the three modules were signed with SHA-256 and a short-lived, self-signed test certificate. The private key remained in memory. Signatories, PE features, exports and direct dependencies were checked on all three copies. The Windows SDK 10.0.26100.0 recognized the signatures. SignTool rejected all three because of the unknown root certificate and noted the missing timestamp. An additional test simulates the termination of the package construction in the case of a time stamp warning. The ZIP and the installed files are still unsigned. The real signing chain and the login to Microsoft Artifact Signing have not been tested.

## Installation and identity

- The x64 module 0.9.2 has SHA-256 `8146abe3366670d309c378633ad4d4a6b5231baf65170e8f90536eddca4ecd7a`. The following sections distinguish the current test stand from previous measurements.

- The installed file is under `%LOCALAPPDATA%\Programs\Common\VST3\Rasp.vst3\Contents\x86_64-win\Rasp.vst3`. The native host read this path from the Windows module when rendering. PE 8664, not a hybrid, also for test host and validator.
- Cubase Pro 16.0.10.208 loaded the module from the path mentioned above. The SHA-256 of Windows module 0.9.1 is `18f0623c440dd7d15cce10e98465a1f8e651ac2171c78bcd63c4b2f64cde8b44`. The SHA-256 of the previous Windows module 0.9.0 is `3962471f01158519074f2adedb516b63ae13ce6ea0375a6dd663043d0e030c4f`.
- The local reference under `build/baseline/Rasp.vst3` It comes from 4d936c8. SHA-256 of the 0.2.0 module is `0fbcffac3c24a19a82e8c292bcf0aef61354419b9d6fe6e4944ab4cefa545649`.
- Component ID `445046206173636C3130705275416152`, Controller ID `44504620726C63743130705275416152`. Both versions report mono in and out, 96 samples at 48 kHz, latency ID 0 and Rasp ID 1 with 35% starting value. The IDs 2 to 6 are Growl, Creaking, Rattle, Rattle Character and Automatic. ID 7 is the host bypass.
- Cubase Pro 16 has found a new effect via scan and lists **Distortion/Mono/Rasp** from **Rasp Audio**. During the general scan, a message appeared about a missing file with error 0x3 without module name. At a later launch, Cubase named RX 10 Breath Control as an unresponsive module and reported that it had put this plug-in on the block list. Rasp could be loaded.

## Results

- Steinberg validator 47/47 for both 0.2.0 and the installed build. The pinned adapter skips invalid IDs and takes over parameter changes even when called without an audio buffer. The validator confirms the restoration of the bypass state. Upon discharge, indications of still held controller or processor references appear depending on the host. The adapter resets these instances for later release. Repeated charging and unloading in the test host worked. A long-term test of memory consumption in the DAW process remains open.
- Pass CTest with both DSP tests. Passed automation and signal tests in its own SDK host and pedalboard at 44.1, 48 and 96 kHz. The test separates the root tone and the additional sideband energy. The limits of the new models are technical plausibility limits, not conclusively calibrated auditory limits.
- The state stored by the old module with 35% and the ride on the sung Ah with 0, 50, 100 and 35% from sample 0, 25000, 52000 and 100000 provided byte-identical float files. The old and new views were opened, scaled and closed at 800, 1088 and 1440 pixels wide. No deviation in the stored state or audio signal. In the visible pedalboard editor, the Preset Fine Grain changed to 24% Rasp and 32% automatic.
- At 48 kHz and 64 samples, a block has 1,333 us time. The first development run under simultaneous computer load missed this deadline 1,273 times. Another run of the original test file missed it 1,578 times. The current version with high-resolution timer and MMCSS Pro Audio occupied 450,000 blocks in ten minutes, zero memory allocations, median 40.3 μs, P99 140.7 μs, P99.9 287.9 μs, maximum 1,757.4 μs and two deadline overruns in the DSP. Including wake latency, 3,352 blocks were delayed. The repeat run yielded P50 38.5 us, P99 150.9 us, P99.9 286.3 us, maximum 3,356 us and also two exceedances. The measurement refers to the sound core before the addition of the host bypass. This is a software measurement without an ASIO device. A clearance for guaranteed operation on 64 samples is open.

## Ten minutes with the loaded VST3

450,000 blocks each with 64 samples at 48 kHz, six simultaneously automated parameters and nine dry vocal takes with one-second pause each. The 142,451 s long input from `tests/pace_input.py` has SHA-256 `fd6951df905aad45ea713eaa8d8adf23c2fb52b21ead87d08fe3d775750ebbda`. The host repeats the input, uses MMCSS Pro audio and a high-definition timer. During the measurements, development work was also carried out on the same computer. The two runs are not an isolated velocity measurement against each other.

| Version | Median μs | P99 μs | P99,9 μs | Maximum μs | process over 1,333.33 μs | Start by deadline | End of period |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.9.0 | 38,7 | 146,9 | 277,9 | 721,4 | 0 | 2.440 | 2.797 |
| 0.9.1 | 43,4 | 152,0 | 298,2 | 931,4 | 0 | 1.997 | 2.311 |

At 0.9.1, the most delayed block started 30.566 ms after its target start and needed 61.6 μs in processing. The slowest call itself included 1,227,434 thread cycles. Both tests reported an error status because of the delayed completion. The views of the plug-in itself remained below the time budget in these two runs. The test does not include ASIO buffers or a measurement of real audio misfires. The older measurement of the DSP alone with two exceedances per run remains part of the assessment.

## ASIO on the development computer

ASIO4ALL v2 actually delivered 64 samples per call to the native test host at 48 kHz. PortAudio used the block size reported by the driver. The test did not open an entrance and only gave out silence. Internally, Rasp processed the nine recordings with six automated parameters. The measurement captures driver messages and computing times. The physical output was not recorded.

With 0.9.1, 450,000 blocks reached a median of 30.9 us, P99 of 125.0 us, P99.9 of 178.3 us and a maximum of 1,644.4 us in 600.004 s. Block 295.314 missed the deadline in `process` and in callback. The driver did not report any dropouts. Between 695 calls were more than two block periods. The longest distance was 12.665 ms. For three repetitions with an identical history without a device, the same block required 81.6, 76.6 and 54.8 us. The cause of the outlier is unclear.

For 0.9.2, the memory access of the pitch search was changed. In two runs, each with 24,000 blocks and the same input, the median dropped from 69,515 to 48,212 thread cycles, P99 from 329,910 to 239,376. This is a single comparison measurement.

### Durability 0.9.2

ASIO4ALL v2 reported 8.75 ms of output latency at 64 samples. Both runs resulted in 450,000 blocks and an internal peak value of 0.687995. In the first run, signal tests and audio file renders were carried out simultaneously. For the second, Cubase and the render jobs were finished.

| 48 kHz, 64 samples | Median μs | P99 μs | P99,9 μs | Maximum μs | DSP over time | Callback over time | Reported misfires | Distances over 2 blocks |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 600,002 s under load | 39,1 | 135,3 | 189,7 | 3.469,2 | 1 | 2 | 0 | 1.794 |
| 600,003 s without render jobs | 24,5 | 112,5 | 166,9 | 1.645,5 | 3 | 4 | 0 | 425 |

The longest intervals between calls were 11,204 and 11,362 ms. The two runs missed the target of zero deadlines. The six conspicuous callbacks had the indices 245518 and 328312 as well as 12086, 357251, 416297 and 425250. When repeating all 450,000 blocks without drivers, the plug-in required 40.3 and 22.9 as well as 17.0, 44.6, 37.2 and 13.5 μs at these locations. A cause cannot be derived from this. In the separate CTest with 7,500 blocks, there were no allocations and no exceedances.

At 128 samples and 48 kHz, 0.9.2 passed a shorter test with 45,000 blocks in 120.002 s. Median 58.6 us, P99 167.7 us, P99.9 255.7 us and maximum 660.8 us. No delays in processing or callback, no reported misfires. 22 intervals longer than two block periods, maximum 11,969 ms. The reported starting latency was 10.083 ms. This short test does not replace a long-term release. Cubase driver settings remained unchanged.

## Installation test 0.9.2

In separate directories, the original version 0.2.0 was installed, updated to 0.9.2 and then restored from the backup. The checksums of all files were correct. Distance, system-wide installation and detection of duplicate search paths were also checked with isolated directories. The original version 0.2.0 has only one DPF license file in the resource directory. The installer accepts this format for returning to the old version.

## Cubase

### Module 0.9.2 installed from the ZIP

The unsigned Windows x64 ZIP has SHA-256 `2d26936e14cd7ed919de8bb59ef32d0045d5838ef881b770a85e5ba3075236e7`. The unpacked bundle passed the validator with 47 of 47 exams, the editor lifecycle and the comparison with 0.2.0 including 1,024 automation points. The installation, update and return to 0.9.1 with the script from the package were checked in separate test folders.

Before installing, the open project status was saved with "New Version" as `Rasp Test-02.cpr` secured. After updating from the ZIP and restarting, Cubase Pro 16 x64 loaded the module with the above checksum from the user-specific search path. `Rasp Test.cpr` contained a monotrack with active insert in slot 1 and 35% Rasp. The new export corresponded to over 132,000 stereo frames at 48 kHz the original export sample-accurate. The test report in the ZIP was produced before this final installation.

### Build and earlier tests

The chanted Ah file was loaded on a new monotrack at 48 kHz. The six parameters could be written via the host. A ride from 0 over 50 and 100 to 35% was read back and rendered. After that, the four test points were removed and Automation Read deactivated. The first build did not respond to the host bypass. This is the reason for the supplemented parameter with ID 7. The test project is locally under `build/cubase/Rasp Test.cpr` and will not be published.

After saving and restarting completely, Cubase 16 has recognized the new parameter bypass. The re-export at 35% Rasp was sample identical to the export before the restart. With the bypass in the Cubase insert, the export was sample identical to the pass with all effects to zero. Both comparisons include 132,000 stereo frames at 48 kHz in Float32, maximum absolute difference of 0 each. Subsequently, bypass was deactivated. The project is ready with Rasp on 35 %, all other controllers on zero and character melodic.

When loading, Cubase can ask for older temporary files from the pool of the originally empty project. The vocal file used `examples/input/ahh.wav` It was available after the restart.

### Upgrade to Cubase 16

The reference `build/legacy-cubase/Rasp 020.cpr` emerged in a new project with the module from 4d936c8. Slot 1 stands at 35%, Slot 2 runs on the same mono track at 0, 0.65, 1.55 and 2.3 s from 0 over 50 and 100 to 35%. Undo removed exactly these four automation points and Redo restored them. Version 0.2.0 did not respond to the host bypass. During the test, the reported switching state remained off and the render was identical.

After opening again with 0.2.0, the four points and the render were unchanged. At the subsequent end of Cubase, a windowless process remained stuck. Cubase produced a freeze dump. After securing, the process had to be ended. The cause has not been clarified. The original project was not overwritten.

After the update to 0.9.1, both instances, all points and the automation read function were received. The render before and after the update was sample identical. The bypass in Slot 2 actually changed the signal now (maximum absolute difference 0.34293). After re-energizing, all 132,000 stereo frames matched the reference exactly again. A project copy is locally `Rasp 020 with 091.cpr` Ready. Cubase ended with 0.9.1 regularly. The project previously created with 0.9.0 `Rasp Test.cpr` After the restart with 0.9.1 also delivered exactly the original samples.

### Automation points in the block

With 0.9.2, the changing sizes 32, 127, 1,024, 1, 93, 64, 511, 3 and 240 samples were also tested. At 44.1, 48 and 96 kHz, the six controllers and the host bypass in the real-time and offline processing modes yielded the same render as the division at the automation points. Maximum absolute deviation 0.

In 0.9.0, the adapter took points within a block too late or jumped over intermediate values. At 48 kHz and 32 samples, the maximum absolute error was 0.01682. From 0.9.1, the new engine takes over each target at the respective offset. At 44.1, 48 and 96 kHz and 32, 127 and 1,024 samples respectively, the error compared to divided blocks was zero. The conditions were identical. In the old mode, the control of 0.2.0 still applies. For 1,024 densely set points in the sung Ah, the result in the native test host was byte-like with the original module.

## Latency

The test under `tests/variants` compares the analysis with 12 and 24 kHz at 48 kHz. For Ah, Mid 11 and EMVD High, the higher rate required about 1.5 to 1.8 times as much computing time. At mid-11, the proportion of effect energy above 6 kHz was -58.2 and -19.2 dB, respectively. The brighter version offers more friction, on the two sung phrases the use for the melody was small. This is not an isolated aliasing measurement. The 5 and 10 ms forward reduction in the effects at the end of the voice changed the three segments at 12 kHz relative to the input by at most −53.8 dB. The selected version remains at around 12 kHz and zero additional foresight. The 24 ms measurement window and the 6 ms analysis step relate to the response time. The audio path is delayed at 48 kHz by 2 ms.

## Listening comparison

### Creaking in 0.9.2

The comparison in `build/listen092/index.html` contains twelve human vocal takes, each with a dry track and six hidden A/B pairs from offline model and VST3. All 156 files were checked against the stored checksums. Within one take, the loudness difference was less than 0.01 LU. The highest quadruple interpolated peak was −4.54 dBFS. None of these files belong to the ZIP.

At 92% creaking, the number of analysis windows dropped from 4,465 to 1,775 with a deviation of more than 50 cents, at 14,536 voiced windows of the dry recording. In 90 instead of 248 windows no allocation was possible. The tracker can follow the lower pulse. This is not proof of a changed sung note. The 60 VST3 listening files of the remaining five settings are equal to 0.9.1 byte.

For the ranges of partials and sidebands, only the nine original offline references were used; 12 out of 72 VST3 renders are at least one value outside of these ranges, including Low 9 with Growl. Mid 14 and High 22 remained in the area. The three additional phrases were heard for the revision of Creaking. For another independent test, new recordings are necessary.

Listening to selected clips with creaking. times in seconds from the beginning of the respective listening file. The evaluation applies to the sections.

| Take and start | Melody and Vocal | Consonants, effect and background noise |
|---|---|---|
| Ah 0,00 | Uniform pitch and open Ah | No consonant. Short rough start, no continuous second tone. |
| EMVD High 9,95 | Rise and brighter, long vowel to follow well | Clear syllables with short rubbing. No sudden jump down. |
| EMVD Low 8,00 | Deep, soft ending is preserved | The final sound and the breath are clear. Hardly any additional creaking. |
| Female 3,42 | The quiet, airy voice remains in front | The S remains narrow. Short rough coloring on the vowel, no permanent humming. |
| High 8 17,00 | Fast change and bright vowels still separable | Sharp S-sounds remain audible. Grain in individual syllables. |
| High 18 3,16 | Short high tones retain their contour | The sizzling sounds are clear. The creep in rapid change is rather weak. |
| High 24 7,10 | Tight, bright sound remains on the same line | Breath and sound remain free. Short rough flutter in transition. |
| Mid 11 2.62 | Final vowel held remains uniform | Soft transitions, short creaking before the long note. |
| Mid 20 6,82 | Bright voice and descending syllables recognizable | The F stands out. Low extra friction, clear break. |
| Low 9 14.75 | Low Vocal Remains Full and Stable | Syllables remain understandable. Significantly shorter accent, longest marking 96 instead of 440 ms. |
| Mid 14 10,34 | The pitch remains audible under the rough attack | F and breath. Rasp acts longer, Rattle Bold hums easily. |
| High 22 8,20 | The emphasized note remains ahead | Well-separated breath. Short accent without audible octave shift. |

At High 22 from 11.67 s, Rattle Bold is a fast, somewhat electronic buzz below the high note. The tracker follows the lower grid for around 1.74 s. Melodic seems more reserved in this passage. The personal listening approval by Johann is pending.

### Previous experiments

The local A/B couples in `build/listen` Compare the offline render and the native plug-in output at the same volume. The identifier is per voice in key.json. Material is exclusively the nine human singing takes. The doses recorded under tests/listen.py are comparison settings.

- Ah, 0 to 2.49 s and Mid 11, 1 to 4.4 s. The Rasp edge is audible in the vowel. The pitch remains recognisable. Rattle sounds slightly softer in the held Ah than the groups in the offline attempt.
- EMVD High, 10.5 to 13.9 s. The first Growl intervened too much in the ending. After reduction of the modulation, the melody moves forward. The ending remains rougher in the real-time path than in the precalculated version.
- High 8 from 10 s, High 24 and Mid 20 from 6 s. Automatic and Growl were reduced after the first comparison. On fast syllables from High 18 from 4 s the accents deviate audibly. In the soft voice from 4 s and EMVD Low from 8 s Rattle remains cautious.
- The plug-in and offline model are not the same tonally.

## Arm builds on Windows x64

On the same development computer, the targets ARM64 and Arm64EC were additionally built with the Microsoft crosscompiler 19.44.35221, Windows SDK 10.0.26100.0 and Ninja as a release. The tools were matched with the associated local Microsoft catalogue. The Classic Build Used `arm64-win`, which is with `/arm64EC` Compiled build `arm64ec-win`. The tests check the identifier and the hybrid pointer of the finished PE file.

| Objective | PE | Hybrid hybrid | Tested |
|---|---|---|---|
| ARM64 | AA64 | No | Plug-in and both DSP test programs |
| Arm64EC | 8664 | Yes | Plug-in and both DSP test programs |

Microsoft's Dumpbin confirms exports of both modules `GetPluginFactory`, `InitDll` and `ExitDll`. The Arm files are intended for a test on Windows 11 Arm. Only the x64 version was executed on the development computer.

### Combined Windows Archive 0.9.2

After securing as `Rasp Test-03.cpr` The x64 bundle was replaced by the combined bundle. Cubase 16 x64 loaded the x64 file with the same hash after restarting. The export with the active insert at 35% remained sample identical over 132,000 stereo frames.

The unsigned ZIP for all three Windows architectures has SHA-256 `dab78d2d9795a85bf8a78a63c5e1cc5935d8e72ba434fcd5124e4f671f93a4e0`. For both arm targets, PE and hybrid features also match the respective plug-in architecture for the test host and validator. All three plug-ins directly import the same seven Windows DLLs. The package does not include the ASIO test host or the compiler. An x64 module placed under the EC path led to the termination of the packaging in the negative test.

On x64, the unpackaged package consisted of the validator (47/47), the editor lifecycle, the signal tests in SDK host and pedalboard as well as the comparison with the 0.2.0 automation. The SDK host selected `x86_64-win`. Update from the x64 package, complete return from the backup and uninstallation were successful in isolated test directories.

In the additional ASIO run with thread cycle measurement, 48 kHz, 64 samples and all six controllers, 450,000 blocks resulted in a median of 29.5 us, P99 of 118.4 us, P99.9 of 167.7 us and a maximum of 1,493.1 us in 600.003 s. No reported misfires, 498 intervals over two block periods, maximum 11.825 ms. Three blocks missed the deadline. The cycles for the thread were in all three places below the P99 of 329.072. The processor number did not change during these three calls between the measurement points. A conclusion about the cause is thus not possible.

| Block | Duration μs | Thread cycles | Replay μs | Replay cycles |
|---|---:|---:|---:|---:|
| 95.301 | 1.464,6 | 300.202 | 15,6 | 44.568 |
| 99.167 | 1.493,1 | 244.421 | 15,7 | 47.371 |
| 253.628 | 1.461,7 | 166.778 | 26,6 | 75.401 |

## Still open

Still pending are the long-term test of unloading in the DAW, the trouble-free playback via an audio interface, real Windows Arm and macOS tests, signatures, installation and return samples on clean systems. No usable local Authenticode certificate found. No release released.
