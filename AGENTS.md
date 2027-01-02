# Working on Whisky and Cigars

Read [concept.md](concept.md) first for the sound target, measurements and outstanding work. See the [README](README.md) for native build commands.

- Treat macOS ARM64, Windows x64 and Windows ARM64 as equal targets. For architecture changes check the actual Mach-O or PE module type, VST3 bundle path and loading in a matching native host.
- Preserve the plug-in ID, parameter identity, 0 to 100% range, 35% default and mono bus layout for existing sessions. Report the actual latency to the host.
- Allocate and precompute in `prepare`. Keep `run` and `process` bounded and free of locks and I/O.
- For DSP changes run native CTest and the signal tests through the built VST3 wherever a matching host is available. At high settings check both the melodic pitch and secondary pulsation. Spectral tests establish coupling. Judge naturalness by listening at matched levels.
