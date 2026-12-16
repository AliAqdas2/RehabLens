# RehabLens Android MVP

Native Kotlin app. Plans: [../PLAN.md](../PLAN.md), [../ARCHITECTURE.md](../ARCHITECTURE.md).

## Prerequisites

- JDK 17+
- Android SDK (set `ANDROID_HOME` or create `local.properties` with `sdk.dir=`)
- The model bundle at `artifacts/final_mp_v1/` (gitignored)

## Build

```bash
cd mobile/android
./gradlew :core:test
./gradlew :app:assembleDebug
```

`preBuild` copies the bundle into `app/src/main/assets/final_mp_v1/` and fails if any SHA-256 in `SHA256SUMS` does not match. Those assets are gitignored.

The APK does not request `INTERNET`. Camera frames stay in memory.

## Install

```bash
./gradlew :app:installDebug
```

## Live session

Open it with "Start guided session" on the camera screen. The trained recognizer decides which of the
16 catalog exercises is being done. The logic is in `core/.../core/live`, the screen in `app/.../app/live`.

Debug builds also install a "RehabLens Replay" launcher icon, which plays the synthetic clips in
[replay/](replay/README.md) through the same screen.

```bash
./gradlew :app:recordRoborazziDebug            # screen snapshots, written to app/src/test/snapshots
./gradlew :app:connectedDebugAndroidTest       # golden windows through the real TFLite models, on a device
```
