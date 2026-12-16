# Step B: Commit the baseline

**Goal:** the guided session already built is safely in git, in four commits that each build. No new features.
**Plan:** [05 §1 and §6](../05_EXECUTION_TESTING_COMMITS.md)

Paths are relative to `mobile/android/` unless they start at the repository root.

## B1 (Raza): protect tokens, add plans

1. Add `mobile/android/.kotlin/` to the root `.gitignore`, next to the existing uncommitted lines for the token scripts and `commit-rules.md`.
2. Check: `git check-ignore raza-commit.sh Shahmeer-commit.sh commit-rules.md .env` lists all four.
3. Stage `.gitignore` and `plans/New_UI/`.

`chore(repo): ignore commit tokens and add UI redesign plans`

## B2 (Shahmeer): live session engine

- `core/src/main/kotlin/com/rehablens/core/live/`, `core/src/test/kotlin/com/rehablens/core/live/`
- `core/…/counter/RepCounter.kt` (read-only baseline)
- `ml/…/TfliteModels.kt` (implements `SessionModels`)
- `replay/`, and `ml/scripts/make_live_session_replays.py` at the repository root

**Check:** `./gradlew :core:test :app:assembleDebug` passes **with only these files**, not with the rest still in the working folder. Test the commit in a temporary `git worktree`, then remove it.

`feat(core): add live session engine for all 16 exercises`

## B3 (Raza): guided session screen

- `app/…/live/`, `app/src/debug/`, `app/src/androidTest/`, `app/src/main/res/font/`, `app/src/main/assets/licenses/`
- `MainActivity.kt`, `ui/LiveScreen.kt`, `session/AnalysisPipeline.kt`, `strings.xml`
- `build.gradle.kts` and `app/build.gradle.kts`, `README.md`
- `app/src/test/…/LiveSessionScreenTest.kt` and `app/src/test/snapshots/`
- `AndroidManifest.xml`: **only** the `LiveSessionActivity` entry

**Check** (same worktree method): `:core:test :app:testDebugUnitTest :app:verifyRoborazziDebug :app:assembleDebug`.

`feat(app): add guided live session screen`

## B4 (Shahmeer): no internet permission

- The rest of `AndroidManifest.xml` (removes `INTERNET` and MediaPipe's upload service)
- `app/src/test/…/OfflineTest.kt`

**Check:** all of the above, and `aapt2 dump permissions` on the APK doesn't list `INTERNET`.

`fix(app): remove internet permission added by mediapipe`

## Done when

- [x] `git status` is clean, and `origin/master` equals `HEAD`.
- [x] No ignored file was committed: `git ls-files | grep -iE 'commit\.sh|commit-rules|\.env$'` prints nothing.
- [x] All four authors are right and no message has a trailer.
- [x] The tracker in plan 05 §7 is filled in. Its update goes into the next step's commit.
