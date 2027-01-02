# Developing Whisky and Cigars

Read the [sound targets and compatibility contract](../concept.md) before changing the engine. The [build recipes](../README.md#build-from-source) produce a plug-in without installing it. Run the commands below from the repository root.

## Set up once per clone

Use Python 3.13 for the same environment as CI. Keep the virtual environment in place while the hook is installed.

**Windows PowerShell**

```powershell
py -3.13 -m venv .venv-dev
.\.venv-dev\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv-dev\Scripts\python.exe -m pre_commit install --install-hooks
.\.venv-dev\Scripts\python.exe -m pre_commit run --all-files
```

**macOS or Linux**

```sh
python3.13 -m venv .venv-dev
. .venv-dev/bin/activate
python -m pip install -r requirements-dev.txt
python -m pre_commit install --install-hooks
python -m pre_commit run --all-files
```

Git now checks staged files. Ruff catches Python syntax and name errors. Other hooks parse YAML and JSON, flag conflict markers and private keys, block new audio and package files, and match the first changelog entry to CMake. The approved audio paths are listed in [.pre-commit-config.yaml](../.pre-commit-config.yaml). Review the origin and license of any replacement. To remove the hook, run `python -m pre_commit uninstall` in the environment before deleting it.

## Where to make a change

| Area | Start here | Preserve |
|---|---|---|
| Parameters, state and presets | [Controls.h](../src/Controls.h), [StateReader.h](../src/StateReader.h), [Presets.h](../src/Presets.h) | IDs, normalized ranges, defaults and legacy session recall |
| Plug-in and host integration | [WhiskyAndCigarsPlugin.cpp](../src/WhiskyAndCigarsPlugin.cpp), [Automation.inc](../src/Automation.inc), [CMake](../CMakeLists.txt) | Mono routing, bypass, sample offsets and reported latency |
| Sound | [WhiskyAndCigarsDSP.h](../src/WhiskyAndCigarsDSP.h), [Motion.h](../src/dsp/Motion.h), [Correlation.h](../src/dsp/Correlation.h) | Allocate in prepare. Keep audio callbacks bounded and free of locks and I/O |
| Editor | [WhiskyAndCigarsUI.cpp](../src/WhiskyAndCigarsUI.cpp), [faceplate](../plugin/whisky-and-cigars.jpeg) | Match hit areas to rendered controls across sizes and legacy mode |
| Distribution | [Resource inventory](../scripts/check_resources.py), [release guide](../RELEASE.md) | Only the intended binaries, artwork, notices and documentation |

## Choose a test

For rapid VST3 comparisons on the development PC, open the [local voice lab](voice-lab.md). It uses private Omnivocal prints and works with Cubase closed.

Activate the environment for commands using `python`. On Windows run `.\.venv-dev\Scripts\Activate.ps1` or use the interpreter path above.

1. **Every native change** — build the three targets in the [README](../README.md#build-from-source) and run CTest. Use `--no-tests=error`. The smoke test checks signal behavior at 44.1, 48 and 96 kHz. The modern test also checks allocation, state, presets and motion.
2. **Host, state or UI** — follow the [native host recipe](../CONTRIBUTING.md#native-host-on-windows-x64). Run the SDK validator, signal tests and editor checks. For UI work, capture the actual editor after resize and verify preset changes, fine adjustment, reset and keyboard focus.
3. **Sound or timing** — add a regression case and compare level-matched vocals. Follow the [listening protocol](../CONTRIBUTING.md#listening) and the [ASIO procedure](../CONTRIBUTING.md#asio-on-windows-x64). Keep all new recordings and reports in an ignored build directory.
4. **Packaging** — run `python tests/check_package.py build/win/bin/whisky-and-cigars.vst3` and `python tests/test_signing.py` on Windows. Test the final combined ZIP separately using the [release checklist](../RELEASE.md#windows).

## GitHub Actions

[Build and verify Whisky and Cigars](../.github/workflows/build.yml) runs on pull requests, pushes to main and manual dispatch. The Linux job runs all hooks, actionlint, Bash syntax checks and the standalone C++ tests under ASan and UBSan. To check changes to Actions locally with Go installed, run `go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.9`.

Windows and macOS call the [same workflow](../.github/workflows/platform.yml) independently. Windows verifies a single module and the combined archive on each target. Both Mac hosts load the same universal archive produced by the Arm runner. A green build alone does not establish that the module loads in a DAW.

Use the failing job's first error to distinguish configuration, build, format validation and real-time regressions. For a runner change, check the [GitHub runner inventory](https://docs.github.com/en/actions/reference/runners/github-hosted-runners). Keep action references pinned to full commit hashes. Review Dependabot changes to actions and Python packages before merging.

Release tags reuse these checks. See [Preparing a release](../RELEASE.md#github-release-workflow) for permissions, signing and publication.
