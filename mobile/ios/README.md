# RehabLens iOS

Early iOS port of the RehabLens patient app. The Android app in [`../android`](../android) is the reference; this folder follows the same layers so the two stay in step.

| Folder | Role | Android equivalent |
|---|---|---|
| `RehabLens/` | SwiftUI app: screens, view models, camera | `:app` |

## Status

Scaffold only. The app opens on a tab bar with placeholder screens. Pose, models and the live session are not ported yet.

## Build

The Xcode project is generated from `project.yml`, so it is not checked in.

```bash
brew install xcodegen
cd mobile/ios
xcodegen generate
open RehabLens.xcodeproj
```

Requires Xcode 15 or newer; the app targets iOS 17.
