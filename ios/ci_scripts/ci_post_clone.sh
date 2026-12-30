#!/bin/sh
# Xcode Cloud runs this after it clones the repository and before it builds.
set -eu
cd "$CI_PRIMARY_REPOSITORY_PATH"

# Bundle the current game, even if someone forgot to run sync-web.py.
python3 ios/sync-web.py

# Use Xcode Cloud's own build number in the app.
PROJ=ios/Peakline.xcodeproj/project.pbxproj
perl -pi -e 's/CURRENT_PROJECT_VERSION = [0-9]+;/CURRENT_PROJECT_VERSION = $ENV{CI_BUILD_NUMBER};/' "$PROJ"
grep -q "CURRENT_PROJECT_VERSION = $CI_BUILD_NUMBER;" "$PROJ"
echo "Build number set to $CI_BUILD_NUMBER"
