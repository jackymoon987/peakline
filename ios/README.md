# Peakline iOS app

A native SwiftUI app that runs the web game full screen and offline in a `WKWebView`.
The game is served from the app bundle at `app://localhost/`, so it has a proper origin for
saved progress and WebGL textures.

Native extras: landscape only, no status bar, home indicator hidden, edge swipes deferred to the
game, haptics (landings, crashes, knockdowns, wins), sound that follows the silent switch, and a
backup of saved progress in `UserDefaults` that is restored if web storage is cleared.

## Build

```bash
python3 ios/sync-web.py     # copy index.html, tex/ and the bundled libraries into ios/Peakline/Web
cd ios && xcodegen generate # creates Peakline.xcodeproj from project.yml
open Peakline.xcodeproj     # or archive with xcodebuild
```

Run `sync-web.py` again whenever the game changes. The `.xcodeproj` is generated and not committed.

- Bundle ID: `com.peaklinegame.app` (in `project.yml`)
- Version 1.0, build 1 (`MARKETING_VERSION`, `CURRENT_PROJECT_VERSION` in `project.yml`)
- `ExportOptions.plist` uploads to App Store Connect when used with `xcodebuild -exportArchive`.

Bundled third-party files: three.js r128 (MIT, `vendor/three/LICENSE`), Anton and Barlow fonts
(SIL Open Font License, `vendor/fonts/`), Poly Haven textures (CC0, `../tex/CREDITS.md`).
