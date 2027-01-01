# Release

## GitHub release workflow

[Prepare release](https://github.com/johannhartmann/throat-riot/actions/workflows/release.yml) builds both installers. Select **Run workflow** and a branch for a rehearsal. A manual run never creates a tag or release. A matching version tag on main creates an unpublished **draft** after verification. Only the draft job has write access. Signing stays on protected Windows and Mac machines.

### Test installers

Open the successful run and download the following Actions artifacts within seven days. Unpack each artifact separately. Compare the inner file with its `SHA256SUMS` and the **Verify both installer assets** job summary before use. Regular builds also produce these artifacts.

| Artifact | Unsigned test file | Checks |
|---|---|---|
| `installer-Windows` | `throat-riot-X.Y.Z-Windows-unsigned-Setup.exe` | Install, upgrade, backup, conflicting installations and byte comparison on x64 and Arm. Native hosts check x64, ARM64 and Arm64EC. |
| `installer-macOS-universal` | `throat-riot-X.Y.Z-macOS-universal-unsigned.pkg` | Expand the PKG and compare the payload with the universal bundle tested on Intel and Apple Silicon. |

Use unsigned files only for development. An installer from a passing job can still belong to a failed run. Check the entire run before testing. The draft stays empty until the release maintainer uploads signed assets.

### Repository setup

- Enable Actions and allow the pinned GitHub actions in this repository. Leave the default token read-only and allow the draft job to request `contents: write`.
- Restrict creation, movement and deletion of `v*` tags to maintainers. Configure the `release` environment for release tags and require a reviewer where supported. The workflow file alone does not configure these repository protections.
- Keep the signing identities and notary profile off GitHub runners. No signing secrets are needed in pull requests.

### Cut a candidate

1. Review the [acceptance checklist](#acceptance-before-tagging) and the successful main run. Update the version in CMake and the first section of [CHANGELOG.md](CHANGELOG.md) together. The release description comes from the text beneath that heading.
2. On the approved commit run `python scripts/release_info.py --tag vX.Y.Z` using the actual version. Create an annotated tag with `git tag -a vX.Y.Z -m "Throat Riot X.Y.Z"` and push just that tag with `git push origin vX.Y.Z`.
3. The workflow checks main ancestry and version, then [reuses](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows) every build, package and native test. Review the run and approve the release environment. The [GitHub CLI](https://cli.github.com/manual/gh_release_create) creates a draft with the exact source revision and release notes.
4. Download `throat-riot-Windows-combined` and `throat-riot-macOS-arm64` from **that tag run**. Unwrap the outer Actions archives. Compare the inner ZIP hashes with the draft job summary and native logs. Use the same source revision on both signing machines. Never replace a failed tag with another commit.

### Sign and publish

Extract the verified Windows ZIP to `build/candidate`. All three source paths can point to the combined bundle. Use the signing commands below with these paths.

```powershell
$bundle = 'build/candidate/throat-riot.vst3'
$sources = @($bundle,'--arm64',$bundle,'--arm64ec',$bundle)
```

On macOS use `ditto -x -k throat-riot-macOS-arm64.zip build/mac/bin` before the packaging step. Test both signed packages on clean machines. Assemble the two final files and the two manifests in separate `windows` and `mac` directories on the release machine. From their parent directory with Bash and an authenticated GitHub CLI, run the following with the actual tag.

```sh
set -euo pipefail
tag=vX.Y.Z
win="throat-riot-${tag#v}-Windows-Setup.exe"
mac="throat-riot-${tag#v}-macOS-universal.pkg"
(cd windows && shasum -a 256 -c SHA256SUMS)
(cd mac && shasum -a 256 -c SHA256SUMS)
mkdir final
cp "windows/$win" "mac/$mac" final/
(cd final && shasum -a 256 "$win" "$mac" > SHA256SUMS)
test "$(gh release view "$tag" --json isDraft --jq .isDraft)" = true
gh release upload "$tag" "final/$win" "final/$mac" final/SHA256SUMS
```

Review the draft and download the three assets again. Verify `shasum -a 256 -c SHA256SUMS` and the signatures before using **Publish release**. If an input, test or signature fails, leave the draft unpublished. For a regression, mark the release as affected and direct users to the previous verified version and the [rollback instructions](README.md#windows).

## Windows

Install `pefile` with `python -m pip install pefile==2024.8.26`. Extract each Windows artifact into its own directory. Each must contain a complete `throat-riot.vst3`. For an unsigned x64 build run `python scripts/package.py build/win/bin/throat-riot.vst3 --out build/local`. Choose a new output directory.

CI packs the three individual modules together as `throat-riot-Windows-combined`. Each native Windows host first loads its individual package and then this shared archive. Checksum, PE features and actually loaded path must be correct. The following commands check the unsigned package with the three local build directories.

```powershell
$sources = @('build/win/bin/throat-riot.vst3','--arm64','build/arm64/bin/throat-riot.vst3','--arm64ec','build/arm64ec/bin/throat-riot.vst3')
python scripts/package.py @sources --out build/combined
$zip = (Get-ChildItem build/combined -Filter '*.zip' -File).FullName
python tests/check_package.py @sources --archive $zip
Expand-Archive -LiteralPath $zip -DestinationPath build/combined/unpacked
```

When cross-compiling the Arm test hosts on x64, set `-DSMTG_RUN_VST_VALIDATOR=OFF` for the cross build. Run `validator.exe -selftest` on native hardware before passing the extracted bundle to the validator. Keep self-tests enabled for native builds.

Install NSIS 3 and set `$compiler = Join-Path ${env:ProgramFiles(x86)} 'NSIS\bin\makensis.exe'`. Add `--installer $compiler` to the combined packaging command to reproduce the unsigned setup. Verify SignTool, certificate validity and permissions on the protected release machine. Use the same three tested inputs in `$sources`. Set `SIGN_TIMESTAMP` to an RFC 3161 service URL. Put SignTool on PATH or specify `--signtool`.

For a certificate in the personal certificate store, set `SIGN_CERT` to its 40-character hexadecimal thumbprint without spaces.

```powershell
python scripts/package.py @sources --cert $env:SIGN_CERT --timestamp $env:SIGN_TIMESTAMP --installer $compiler --out build/signed
```

For [Microsoft Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations), verify the identity and public trust profile, grant the release identity signing rights and match the client architecture to SignTool. Set `SIGN_DLIB` to the verified `Azure.CodeSigning.Dlib.dll` and `SIGN_METADATA` to the local JSON with the regional HTTPS endpoint at `codesigning.azure.net`, `CodeSigningAccountName` and `CertificateProfileName`. Keep credentials, profile and client outside the repository and package.

```powershell
python scripts/package.py @sources --dlib $env:SIGN_DLIB --metadata $env:SIGN_METADATA --timestamp $env:SIGN_TIMESTAMP --installer $compiler --out build/signed
```

The script signs and verifies all three modules before building the installer, then signs and verifies Setup itself. A failure or warning from `signtool verify /pa /all /tw` fails the command. Use the EXE and manifest from `build/signed/installer` for upload. Test with `python tests/windows_installer.py build/signed/installer build/signed/throat-riot.vst3` on clean systems. On Arm record the Cubase process architecture and confirm it loaded the Arm64EC module.

### Internal signing test without release credentials

```powershell
python tests/test_signing.py
pwsh -NoProfile -File tests/signing.ps1 -Bundle build/combined/throat-riot.vst3
```

Python tests mock signing and failed timestamp verification. The PowerShell probe uses an ephemeral in-memory key on three copies inside `build/TEST-ONLY-…`. It checks signers, PE format and the expected trust failure. It leaves the certificate store unchanged and uses no timestamp or signing service. Release acceptance still requires the real signing identity.

## macOS

Use the universal bundle from `throat-riot-macOS-arm64` tested by both native hosts. Match its SHA-256 to both logs before signing. Set `APP_SIGN_ID` and `PKG_SIGN_ID` to the respective Developer ID identities and `NOTARY_PROFILE` to the configured notarytool keychain profile. Keep secrets in the keychain.

```sh
bash scripts/package-mac.sh build/mac/bin/throat-riot.vst3 build/signed-mac
```

For a rehearsal only, use `bash scripts/package-mac.sh --unsigned build/mac/bin/throat-riot.vst3 build/test-mac`. The default command requires both identities and the notary profile. Check the signed installer on Apple Silicon and Intel via Gatekeeper. Test the installed version in both native hosts.

## Acceptance before tagging

1. Reinstall all packages, load older project copies, check in Cubase Insert, Bypass, Automation, Undo, multiple instances, editor, save and bounce after reloading.
2. Document update, uninstallation and return to the previous version. Log OS, host, processor, loaded path, commit, compiler, results and known deviations.
3. Verify the [acceptance criteria](concept.md#common-acceptance-criteria), including timing and personal listening. Rebuild and retest failed candidates.
4. After approval, tag the verified commit. Recheck the signed tag builds before publication. Exclude recordings, test projects, keys and unsigned CI archives from release assets.
