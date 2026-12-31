#!/bin/sh
# Xcode Cloud runs this after each xcodebuild. A failure here fails the build,
# so an app with missing game files never reaches testers.
set -eu
[ "${CI_XCODEBUILD_ACTION:-}" = archive ] || exit 0
[ "${CI_XCODEBUILD_EXIT_CODE:-1}" = 0 ] || exit 0

WEB="$CI_ARCHIVE_PATH/Products/Applications/Peakline.app/Web"
for f in index.html models/rider.glb tex/env.hdr tex/rock_nr.jpg tex/rock_face_03_diff.jpg \
  vendor/fonts/fonts.css vendor/three/build/three.min.js \
  vendor/three/examples/js/loaders/GLTFLoader.js vendor/three/examples/js/loaders/RGBELoader.js; do
  [ -s "$WEB/$f" ] || { echo "error: missing in app: Web/$f"; exit 1; }
done
[ -s "$CI_ARCHIVE_PATH/Products/Applications/Peakline.app/PrivacyInfo.xcprivacy" ] || { echo "error: missing in app: PrivacyInfo.xcprivacy"; exit 1; }
echo "Game files present"
