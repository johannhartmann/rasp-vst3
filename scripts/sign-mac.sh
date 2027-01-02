#!/bin/bash
# Keep the signing identities and notary key local to this job.
set -euo pipefail
: "${MACOS_CERTIFICATE_P12:?Missing certificate archive}"
: "${MACOS_CERTIFICATE_PASSWORD:?Missing certificate password}"
: "${NOTARY_KEY_P8:?Missing App Store Connect key}"
: "${NOTARY_KEY_ID:?Missing key ID}"
: "${NOTARY_ISSUER:?Missing issuer}"
umask 077
work=$(mktemp -d "$RUNNER_TEMP/whisky-and-cigars.XXXXXXXX")
kc="$work/signing.keychain-db"
original=()
while IFS= read -r path; do
    original+=("$path")
done < <(security list-keychains -d user | sed -E 's/^[[:space:]]*"([^"]+)"$/\1/')
cleanup() {
    security list-keychains -d user -s "${original[@]}" || true
    security delete-keychain "$kc" || true
    rm -f "$work/cert.p12" "$work/key.p8"
}
trap cleanup EXIT
password=$(uuidgen)
security create-keychain -p "$password" "$kc"
security set-keychain-settings -lut 3600 "$kc"
security unlock-keychain -p "$password" "$kc"
printf '%s' "$MACOS_CERTIFICATE_P12" | base64 -D > "$work/cert.p12"
security import "$work/cert.p12" -k "$kc" -P "$MACOS_CERTIFICATE_PASSWORD" \
    -T /usr/bin/codesign -T /usr/bin/pkgbuild -T /usr/bin/productsign
rm -f "$work/cert.p12"
security set-key-partition-list -S apple-tool:,apple: -s -k "$password" "$kc" >/dev/null
security list-keychains -d user -s "$kc" "${original[@]}"
APP_SIGN_ID=$(security find-identity -v -p codesigning "$kc" | sed -n 's/.*"\(Developer ID Application: .*\)"/\1/p')
PKG_SIGN_ID=$(security find-identity -v "$kc" | sed -n 's/.*"\(Developer ID Installer: .*\)"/\1/p')
export APP_SIGN_ID PKG_SIGN_ID
printf '%s' "$NOTARY_KEY_P8" | base64 -D > "$work/key.p8"
unset NOTARY_KEY_P8 MACOS_CERTIFICATE_P12 MACOS_CERTIFICATE_PASSWORD
export NOTARY_KEY_PATH="$work/key.p8"
bash scripts/package-mac.sh unpacked/whisky-and-cigars.vst3 signed
