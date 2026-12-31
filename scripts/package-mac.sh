#!/bin/bash
set -euo pipefail
: "${APP_SIGN_ID:?Developer ID Application required}"
: "${PKG_SIGN_ID:?Developer ID Installer required}"
: "${NOTARY_PROFILE:?Keychain profile required}"
bundle=${1:?pass the universal throat-riot.vst3}
dest=${2:?pass a new output directory}
mkdir "$dest"
copy="$dest/throat-riot.vst3"
ditto "$bundle" "$copy"
python3 "$(dirname "$0")/check_resources.py" "$copy"
lipo "$copy/Contents/MacOS/throat-riot" -verify_arch arm64 x86_64
version=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleShortVersionString' "$copy/Contents/Info.plist")
pkg="$dest/throat-riot-$version-macOS-universal.pkg"
codesign --force --options runtime --timestamp --sign "$APP_SIGN_ID" "$copy"
codesign --verify --strict --verbose=2 "$copy"
pkgbuild --component "$copy" --identifier local.audio.throat-riot.vst3 --version "$version" \
    --install-location /Library/Audio/Plug-Ins/VST3 --sign "$PKG_SIGN_ID" --timestamp "$pkg"
pkgutil --check-signature "$pkg"
xcrun notarytool submit "$pkg" --keychain-profile "$NOTARY_PROFILE" --wait --output-format plist > "$dest/notary.plist"
test "$(/usr/libexec/PlistBuddy -c 'Print :status' "$dest/notary.plist")" = Accepted
xcrun stapler staple "$pkg"
xcrun stapler validate "$pkg"
spctl --assess --type install --verbose=2 "$pkg"
(cd "$dest" && shasum -a 256 "$(basename "$pkg")" > SHA256SUMS)
