# RehabLens iOS

Early iOS port of the RehabLens patient app. The Android app in [`../android`](../android) is the reference; this folder follows the same layers so the two stay in step.

| Folder | Role | Android equivalent |
|---|---|---|
| `RehabLens/` | SwiftUI app: screens, view models, camera | `:app` |
| `Packages/RehabLensCore/` | Pure Swift logic: contract constants, bundle loading, joint angle geometry and display conversion | `:core` |

## Status

Scaffold only. The app opens on a tab bar with placeholder screens. Pose, models and the live session are not ported yet.

The bundle JSON files are read straight from `artifacts/final_mp_v1/` at build time, as on Android, so there is only one copy in git.

## Core tests

```bash
cd mobile/ios/Packages/RehabLensCore
swift test
```

## Build

The Xcode project is generated from `project.yml`, so it is not checked in.

```bash
brew install xcodegen
cd mobile/ios
xcodegen generate
open RehabLens.xcodeproj
```

Requires Xcode 15 or newer; the app targets iOS 17.
