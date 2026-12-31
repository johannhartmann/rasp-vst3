# Release

Build all platforms from the same verified commit. Development CI has no signing credentials. Confirm that all five native jobs passed on that commit. Keep unsigned CI artifacts private.

## Windows

Install `pefile` with `python -m pip install pefile==2024.8.26`. Extract each Windows artifact into its own directory. Each must contain a complete `Rasp.vst3`. For an unsigned x64 build run `python scripts/package.py build/win/bin/Rasp.vst3 --out build/local`. Choose a new output directory.

The CI then packs the three individual modules together as `Rasp-Windows-combined`. Each native Windows host first loads its individual package and then this shared archive. Checksum, PE features and actually loaded path must be correct. The following commands check the unsigned package with the three local build directories.

```powershell
$sources = @('build/win/bin/Rasp.vst3','--arm64','build/arm64/bin/Rasp.vst3','--arm64ec','build/arm64ec/bin/Rasp.vst3')
python scripts/package.py @sources --out build/combined
$zip = (Get-ChildItem build/combined -Filter '*.zip' -File).FullName
python tests/check_package.py @sources --archive $zip
Expand-Archive -LiteralPath $zip -DestinationPath build/combined/unpacked
```

When cross-compiling the Arm test hosts on x64, set `-DSMTG_RUN_VST_VALIDATOR=OFF` for the cross build. Run `validator.exe -selftest` on native hardware before passing the extracted bundle to the validator. Keep self-tests enabled for native builds.

Verify SignTool, certificate validity and permissions on the protected release machine. Use the same three tested inputs in `$sources`. Set `SIGN_TIMESTAMP` to an RFC 3161 service URL. Put SignTool on PATH or specify `--signtool`.

For a certificate in the personal certificate store, set `SIGN_CERT` to its 40-character hexadecimal thumbprint without spaces.

```powershell
python scripts/package.py @sources --cert $env:SIGN_CERT --timestamp $env:SIGN_TIMESTAMP --out build/signed
```

For [Microsoft Artifact Signing](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations), verify the identity and public trust profile, grant the release identity signing rights and match the client architecture to SignTool. Set `SIGN_DLIB` to the verified `Azure.CodeSigning.Dlib.dll` and `SIGN_METADATA` to the local JSON with the regional HTTPS endpoint at `codesigning.azure.net`, `CodeSigningAccountName` and `CertificateProfileName`. Keep credentials, profile and client outside the repository and package.

```powershell
python scripts/package.py @sources --dlib $env:SIGN_DLIB --metadata $env:SIGN_METADATA --timestamp $env:SIGN_TIMESTAMP --out build/signed
```

Before signing, check every module version, architecture, hybrid flag and shared resource. The script signs copies with SHA-256. A failure or warning from `signtool verify /pa /all /tw` blocks packaging. Test the extracted archive on clean systems. On Arm record the Cubase process architecture and confirm it loaded the Arm64EC module.

### Internal signing test without release credentials

```powershell
python tests/test_signing.py
pwsh -NoProfile -File tests/signing.ps1 -Bundle build/combined/Rasp.vst3
```

Python tests mock signing and failed timestamp verification. The PowerShell probe uses an ephemeral in-memory key on three copies inside `build/TEST-ONLY-…`. It checks signers, PE format and the expected trust failure. It leaves the certificate store unchanged and uses no timestamp or signing service. Release acceptance still requires the real signing identity.

## macOS

Use the universal bundle from `Rasp-macOS-arm64` tested by both native hosts. Match its SHA-256 to both logs before signing. Set `APP_SIGN_ID` and `PKG_SIGN_ID` to the respective Developer ID identities and `NOTARY_PROFILE` to the configured notarytool keychain profile. Keep secrets in the keychain.

```sh
bash scripts/package-mac.sh build/mac/bin/Rasp.vst3 build/signed-mac
```

Check the installer on Apple Silicon and Intel via Gatekeeper. Test the installed version in both native hosts.

## Acceptance before tagging

1. Reinstall all packages, load older project copies, check in Cubase Insert, Bypass, Automation, Undo, multiple instances, editor, save and bounce after reloading.
2. Document update, uninstallation and return to the previous version. Log OS, host, processor, loaded path, commit, compiler, results and known deviations.
3. Verify the [acceptance criteria](concept.md#common-acceptance-criteria), including timing and personal listening. Rebuild and retest failed candidates.
4. After approval, tag the verified commit. Publish the exact tested packages with SHA256SUMS, source revision, licenses, installation guide and changelog. Exclude audio, test projects, keys and untested CI artifacts.
