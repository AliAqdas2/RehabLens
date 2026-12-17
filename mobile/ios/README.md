# RehabLens iOS

Early iOS port of the RehabLens patient app. The Android app in [`../android`](../android) is the reference; this folder follows the same layers so the two stay in step.

| Folder | Role | Android equivalent |
|---|---|---|
| `RehabLens/` | SwiftUI app: screens, view models, camera | `:app` |
| `Packages/RehabLensCore/` | Pure Swift logic: contract, bundle loading, joint angles, display conversion, rep counters, tilt | `:core` |

## Status

- Done: Today screen with the starter plan, exercise list and details, live session screen with the front camera and the tilt check.
- Core: contract, catalog and policy loading, joint angle geometry, display conversion, rep and circle counters, tilt maths.
- Next: MediaPipe pose on iOS, the LiteRT recognizer and angle models, then the live session engine and cues.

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
