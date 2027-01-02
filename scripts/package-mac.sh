#!/bin/bash
set -euo pipefail
unsigned=false
if [[ ${1:-} == --unsigned ]]; then
    unsigned=true
    shift
else
    : "${APP_SIGN_ID:?Developer ID Application required}"
    : "${PKG_SIGN_ID:?Developer ID Installer required}"
    if [[ -n ${NOTARY_KEY_PATH:-} ]]; then
        auth=(--key "$NOTARY_KEY_PATH" --key-id "${NOTARY_KEY_ID:?}" --issuer "${NOTARY_ISSUER:?}")
    else
        auth=(--keychain-profile "${NOTARY_PROFILE:?Keychain profile required}")
    fi
fi
bundle=${1:?pass the universal whisky-and-cigars.vst3}
dest=${2:?pass a new output directory}
mkdir "$dest"
copy="$dest/whisky-and-cigars.vst3"
ditto "$bundle" "$copy"
python3 "$(dirname "$0")/check_resources.py" "$copy"
lipo "$copy/Contents/MacOS/whisky-and-cigars" -verify_arch arm64 x86_64
version=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$copy/Contents/Info.plist")
pkg="$dest/whisky-and-cigars-$version-macOS-universal.pkg"
args=(--component "$copy" --identifier local.audio.whisky-and-cigars.vst3 --version "$version"
      --install-location /Library/Audio/Plug-Ins/VST3)
if "$unsigned"; then
    pkg="${pkg%.pkg}-unsigned.pkg"
else
    codesign --force --options runtime --timestamp --sign "$APP_SIGN_ID" "$copy"
    args+=(--sign "$PKG_SIGN_ID" --timestamp)
fi
codesign --verify --strict --verbose=2 "$copy"
pkgbuild "${args[@]}" "$pkg"
pkgutil --expand-full "$pkg" "$dest/expanded"
diff -qr "$copy" "$dest/expanded/Payload/whisky-and-cigars.vst3"
if ! "$unsigned"; then
    pkgutil --check-signature "$pkg"
    xcrun notarytool submit "$pkg" "${auth[@]}" --wait --timeout 30m --output-format plist > "$dest/notary.plist"
    test "$(/usr/libexec/PlistBuddy -c 'Print :status' "$dest/notary.plist")" = Accepted
    xcrun stapler staple "$pkg"
    xcrun stapler validate "$pkg"
    spctl --assess --type install --verbose=2 "$pkg"
fi
(cd "$dest" && shasum -a 256 "$(basename "$pkg")" > SHA256SUMS)
