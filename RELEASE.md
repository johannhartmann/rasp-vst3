# Release

## GitHub release workflow

Use [Prepare release](https://github.com/johannhartmann/whisky-and-cigars/actions/workflows/release.yml) on GitHub-hosted runners. The workflow reuses the platform builds, checks the two test installers, signs the verified bundles, then packages and verifies the signed installers. The release build uses the default DSP in the selected commit.

| Trigger | Result |
|---|---|
| Push to main, pull request or manual Build workflow | Unsigned test installers and platform checks |
| Prepare release → Run workflow, sign unchecked | Rehearsal with installer inventory and SHA-256 checks |
| Prepare release → Run workflow, main, sign checked | Signed installer artifacts and Apple notarization, no tag or draft |
| Push `vX.Y.Z` on a commit reachable from main | Both signatures required. Create an unpublished draft with two signed installers and `SHA256SUMS` |

### Repository setup

Use [GitHub environments](https://github.com/johannhartmann/whisky-and-cigars/settings/environments). Restrict `windows-release` and `macos-release` to the main branch and version tags. Restrict `release` to version tags. Protect main and tag creation, updates and deletion. Require a release reviewer where supported. Only the draft job requests write access to contents. Only the Windows signing job requests an OIDC token.

**Windows.** In `windows-release`, set these Actions variables to match the Microsoft Artifact Signing profile.

- `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_CLIENT_ID`
- `AZURE_SIGNING_ENDPOINT`, `AZURE_SIGNING_ACCOUNT`, `AZURE_SIGNING_CERT_PROFILE`, `AZURE_SIGNING_PUBLISHER` (exact certificate simple name)

Use an Azure identity with the Artifact Signing Certificate Profile Signer role scoped to the signing profile. Configure federated trust for issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange` and this repository's [GitHub OIDC subject](https://docs.github.com/en/actions/reference/security/oidc). Read `sub_claim_prefix` from `GET /repos/johannhartmann/whisky-and-cigars/actions/oidc/customization/sub` and append `:environment:windows-release`. After a repository rename, check the Azure federated credential against the returned prefix before signing. The verified subject for this repository is `repo:johannhartmann@200804/whisky-and-cigars@1517812583:environment:windows-release`. A trust rule for another repository does not cover this one. No Windows private key goes to GitHub. The job verifies the pinned Microsoft client digest, signs each of the three DLLs and Setup, checks publisher and timestamp, then runs the isolated installer test.

**macOS.** In `macos-release`, set five Actions secrets.

- `MACOS_CERTIFICATE_P12` contains the base64-encoded PKCS#12 export of Developer ID Application and Developer ID Installer with both private keys.
- `MACOS_CERTIFICATE_PASSWORD` unlocks that export.
- `NOTARY_KEY_P8` contains the base64-encoded App Store Connect key. Set `NOTARY_KEY_ID` and `NOTARY_ISSUER` for that key.

Use the original files from the signing machine. Secrets are scoped to a repository or environment. Keep them out of source, logs and artifacts. The signing step imports the identities into a temporary keychain, signs the universal plug-in and PKG, waits for Apple acceptance, staples the ticket and checks Gatekeeper. The step removes the temporary credentials on exit. Any missing identity or verification failure blocks the draft.

### Test installers

Open the successful run and download the following Actions artifacts within seven days. Unpack each artifact separately. Compare the inner file with its `SHA256SUMS` and the **Verify both installer assets** job summary before use. Regular builds also produce these artifacts.

| Artifact | Unsigned test file | Checks |
|---|---|---|
| `installer-Windows` | `whisky-and-cigars-X.Y.Z-Windows-unsigned-Setup.exe` | Install, upgrade, backup, conflicting installations and byte comparison on x64 and Arm. Native hosts check x64, ARM64 and Arm64EC. |
| `installer-macOS-universal` | `whisky-and-cigars-X.Y.Z-macOS-universal-unsigned.pkg` | Expand the PKG and compare the payload with the universal bundle tested on Intel and Apple Silicon. |

The signed artifacts are `signed-Windows` and `signed-macOS`. A failed run can still contain partial artifacts. Check the entire run before testing. Never publish the unsigned installers.

### Cut a candidate

1. Review the [acceptance checklist](#acceptance-before-tagging). Update the version in CMake and the first section of [CHANGELOG.md](CHANGELOG.md) together. The release description comes from that section.
2. Run a signed rehearsal on main and verify both installers on clean machines. Run `python scripts/release_info.py --tag vX.Y.Z` using the actual version.
3. On the approved commit create an annotated tag with `git tag -a vX.Y.Z -m "Whisky and Cigars X.Y.Z"` and push just that tag with `git push origin vX.Y.Z`. Review the tag run and any environment approval requests.
4. Verify the draft contains exactly `whisky-and-cigars-X.Y.Z-Windows-Setup.exe`, `whisky-and-cigars-X.Y.Z-macOS-universal.pkg` and `SHA256SUMS`. Download the files, run `shasum -a 256 -c SHA256SUMS`, check the signatures and test the installers. Publish the draft manually after approval. Keep a failed candidate unpublished.

## Local packaging for development

The following commands reproduce packaging locally. They are optional for the GitHub release. When reusing the combined Windows bundle, supply its path for all three architectures.

## Windows

Install `pefile` with `python -m pip install pefile==2024.8.26`. Extract each Windows artifact into its own directory. Each must contain a complete `whisky-and-cigars.vst3`. For an unsigned x64 build run `python scripts/package.py build/win/bin/whisky-and-cigars.vst3 --out build/local`. Choose a new output directory.

CI packs the three individual modules together as `whisky-and-cigars-Windows-combined`. Each native Windows host first loads its individual package and then this shared archive. Checksum, PE features and actually loaded path must be correct. The following commands check the unsigned package with the three local build directories.

```powershell
$sources = @('build/win/bin/whisky-and-cigars.vst3','--arm64','build/arm64/bin/whisky-and-cigars.vst3','--arm64ec','build/arm64ec/bin/whisky-and-cigars.vst3')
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

The script signs and verifies all three modules before building the installer, then signs and verifies Setup itself. A failure or warning from `signtool verify /pa /all /tw` fails the command. The EXE and manifest are in `build/signed/installer`. Test with `python tests/windows_installer.py build/signed/installer build/signed/whisky-and-cigars.vst3` on clean systems. On Arm record the Cubase process architecture and confirm it loaded the Arm64EC module.

### Internal signing test without release credentials

```powershell
python tests/test_signing.py
pwsh -NoProfile -File tests/signing.ps1 -Bundle build/combined/whisky-and-cigars.vst3
```

Python tests mock signing and failed timestamp verification. The PowerShell probe uses an ephemeral in-memory key on three copies inside `build/TEST-ONLY-…`. It checks signers, PE format and the expected trust failure. It leaves the certificate store unchanged and uses no timestamp or signing service. Release acceptance still requires the real signing identity.

## macOS

Use the universal bundle from `whisky-and-cigars-macOS-arm64` tested by both native hosts. Match its SHA-256 to both logs before signing. Set `APP_SIGN_ID` and `PKG_SIGN_ID` to the respective Developer ID identities and `NOTARY_PROFILE` to the configured notarytool keychain profile. Keep secrets in the keychain.

```sh
bash scripts/package-mac.sh build/mac/bin/whisky-and-cigars.vst3 build/signed-mac
```

For a rehearsal only, use `bash scripts/package-mac.sh --unsigned build/mac/bin/whisky-and-cigars.vst3 build/test-mac`. The default command requires both identities and the notary profile. Check the signed installer on Apple Silicon and Intel via Gatekeeper. Test the installed version in both native hosts.

## Acceptance before tagging

1. Reinstall all packages, load older project copies, check in Cubase Insert, Bypass, Automation, Undo, multiple instances, editor, save and bounce after reloading.
2. Document update, uninstallation and return to the previous version. Log OS, host, processor, loaded path, commit, compiler, results and known deviations.
3. Verify the [acceptance criteria](concept.md#common-acceptance-criteria), including timing and personal listening. Rebuild and retest failed candidates.
4. After approval, tag the verified commit. Recheck the signed tag builds before publication. Exclude recordings, test projects, keys and unsigned CI archives from release assets.
