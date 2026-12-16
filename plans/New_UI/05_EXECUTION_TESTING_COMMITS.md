# 05: Execution, testing and commits

**Status:** steps B to 6 built, phone test open · **Covers:** all steps in [01](01_AUDIT_AND_DESIGN_SYSTEM.md)–[04](04_LOCAL_DATA.md)

## 1. Order

**How the files work together:** plans 01–04 say *what* to build. Each step also gets its own file in [`steps/`](steps/) that says *how*: exact files, ordered tasks, tests and the commit. Work from the step file.

- Written now: [B baseline](steps/STEP_B_BASELINE.md), [1 design system](steps/STEP_01_DESIGN_SYSTEM.md), [2 local data](steps/STEP_02_LOCAL_DATA.md), [3 navigation and Today](steps/STEP_03_NAVIGATION_AND_TODAY.md), [4 exercises](steps/STEP_04_EXERCISES.md), [5 live sequence](steps/STEP_05_LIVE_SEQUENCE.md), [6 selected exercise](steps/STEP_06_SELECTED_EXERCISE.md).
- Steps 7–12 get their file just before they start, because they depend on code and phone results that don't exist yet. Writing and reviewing that file is the first task of the step.

One step at a time. A step starts only when the one before it is tested, committed and pushed.

| Step | Scope | Plan | Needs | Author |
|---|---|---|---|---|
| **B1** | Ignore the token scripts and `.kotlin/`; commit these plans | – | – | Raza |
| **B2** | Baseline: live session engine in `:core` and `:ml`, its tests, replay clips and their script | – | B1 | Shahmeer |
| **B3** | Baseline: guided session screen, fonts, replay launcher, snapshots, on-device model test | – | B2 | Raza |
| **B4** | Baseline: remove the `INTERNET` permission, with its test | – | B3 | Shahmeer |
| **1** | Design system | 01 §5 | B4 | Raza |
| **2** | Database and repositories | 04 | B4 | Shahmeer |
| **3** | Navigation and Today | 02 §1–2 | 1, 2 | Raza |
| **4** | Exercises list and detail | 02 §3 | 3 | Shahmeer |
| **5** | Live: sequence, overlay after the first rep, targets per exercise | 03 §2 | 4 | Raza |
| **6** | Live: count only the selected exercise | 03 §3 | 5 | Shahmeer |
| **7** | Live: screen and camera area | 03 §4 | 6 | Raza |
| **8** | Save sessions, Summary | 02 §4, 04 §5 | 7 | Shahmeer |
| **9** | Progress and history | 02 §5 | 8 | Raza |
| **10** | Care team, settings, about; remove the old live screen | 02 §6 | 9 | Shahmeer |
| **11** | Full device test and fixes | §4 | 10 | Raza |
| **12** | Update `mobile/PLAN.md`, `ARCHITECTURE.md`, `TESTING.md`, READMEs, and write `mobile/DEVICE_REPORT.md` | – | 11 | Shahmeer |

Total: 8 commits each. Between steps 5 and 8, sessions are still saved by the existing JSON code, so nothing is lost in between.

`mobile/PLAN.md` and `ARCHITECTURE.md` currently say that history is out of scope and the summary is cleared on exit. This redesign changes both decisions, and step 12 records that.

## 2. For every step

1. Read the step file, its plan section and the affected code. If the code disagrees with the plan, update the plan first.
2. Build only that step.
3. Run the automated checks (§3).
4. Try the affected screens on the emulator, then on the phone if the step touches the camera, models, sensors or storage.
5. Check the regression list (§5).
6. The step's author reviews the change and the results, and agrees to commit it.
7. Tick the acceptance boxes, commit and push (§6), and update the tracker (§7).

**A step that fails its acceptance criteria isn't committed as done.** If a criterion can't be met, write down the measured result and decide together.

## 3. Automated checks

```bash
cd mobile/android
export JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home"   # this Mac
./gradlew :core:test :app:verifyRoborazziDebug :app:testDebugUnitTest :app:assembleDebug
./gradlew :app:connectedDebugAndroidTest     # golden windows through the real TFLite models
```

Run `recordRoborazziDebug` only for an intended visual change, and look at every changed picture before committing it.

| Layer | What it proves |
|---|---|
| Golden parity (`:core`) | features, counters and cues equal the Python reference |
| Engine tests with the 16 replay clips | phases, counting, selection, targets, pause, loss of body |
| `core/…/program` tests | dates, weeks, completion, progress values |
| Room tests | storage, rollback, import, migration |
| Snapshots | every screen state at 390×844 and 360×640 (1.3× font); live also at 412×915 |
| Golden models on a device | TFLite on the phone equals the bundle |

The replay clips are **synthetic** and use a scripted model. They test logic only. They can't show that recognition or counting works on people.

## 4. Testing on a real phone

**Device:** Samsung S23+ (SM-S916B, Android 17). Add one small or mid-range phone if the team has one. Installing replaces the RehabLens debug app on that phone, so ask its owner each time, and always name the target (`adb -s <serial>`).

**A. Camera and lifecycle** (steps 3, 5, 7, 11)
- [ ] Permission: allow, deny, deny twice then enable it in settings, revoke while the app is in the background.
- [ ] Front and rear camera, and switching during a session.
- [ ] Home button, incoming call, screen lock, another app using the camera.
- [ ] The camera is off on every screen except the live session.
- [ ] Low light, bright window behind the patient, phone tilted over 30°.

**B. Recognition and counting** (steps 5, 6, 11)

People perform the exercises while a second person counts aloud. The human count is the truth. Write down numbers only, record no video.
- At least 2 people, all 16 IDs, 10 reps each, front camera, phone upright 2 m away.
- Repeat 4 exercises (one per posture, plus the pendulum) with the rear camera and from a second angle.

| Measure | Target |
|---|---|
| Selected exercise wrongly called different | ≤ 2 of 16 per person |
| Correct side shown | ≥ 14 of 16 per person |
| A different exercise on purpose: put on hold | report time and reps counted before it |
| Reps within ±1 of 10 | ≥ 90% of trials |
| Reps exactly 10 | report; no target yet |
| Overlay appears before the first completed rep | never |

**C. Unsupported movements** (step 6, 11): the 8 movements in plan 03 §3, 30 s each, by 2 people.

| Measure | Target |
|---|---|
| Trials with any counted rep | ≤ 1 of 16 |
| Trials where "This looks like …" appears | report |

These targets are ours and provisional. They are **not** clinical validation, and the counters keep their "Experimental" label. If a target is missed, report it. Don't change the target afterwards.

**D. Performance** (step 7, 11), 10-minute session

| Measure | Target |
|---|---|
| Pose rate | ≥ 15 per second throughout, aim 24+ |
| Camera to skeleton delay | median ≤ 100 ms, p95 ≤ 150 ms |
| Heat, battery, memory | report |

**E. Data** (steps 2, 8, 11): kill the app mid-session, restart the phone, install an update over the old version, change the time zone.

**F. Accessibility** (steps 3–10): TalkBack through Today → session → Summary, 1.3× font, touch targets.

**Results (fill in, including failures)**

| Date | Step | Device / person | Test | Result | Action |
|---|---|---|---|---|---|
| | | | | | |

## 5. Regression list

- [ ] Golden parity and golden model tests pass.
- [ ] All 16 clips are counted correctly when selected.
- [ ] Pause, resume, rest, end early, and background auto-pause work.
- [ ] No tip, range or guide when the start position is unknown or the person isn't clearly visible.
- [ ] No degrees for IDs 10, 11, 12, 14, 15 and 16.
- [ ] No `INTERNET` permission, no stored images or landmarks.
- [ ] Earlier saved sessions and plans still open.

## 6. Commits

Follow `commit-rules.md` (kept on this Mac, not in git). Read it before the first commit. What matters here:

- **Authorship is set per commit** through `GIT_AUTHOR_*` and `GIT_COMMITTER_*`, with the names and noreply addresses in that file. The machine's Git config isn't changed.
- `raza-commit.sh` and `Shahmeer-commit.sh` don't commit anything. Each only sets a `token` variable for **pushing**.
- Messages: `type(scope): description`. **No** co-author, "generated by" or any AI attribution line.
- Direct commits to `master`, as the repository does now.

**Each commit**
1. `git status`, then stage **named paths only**. Never `git add -A` or `git add .`.
2. Check the staged files: no `.env`, token scripts, keys, APKs, or unrelated changes.
3. Commit with the step author's variables.
4. `git log -1 --format='%an <%ae> | %cn%n%B'` shows the right person and no trailers.
5. With shell tracing off (`set +x`), load that person's token, push as `commit-rules.md` describes, then `unset token`. Never print it, put it in a remote, or write it to a file.
6. `git fetch origin` and check that `origin/master` equals `HEAD`. Pushing to a URL doesn't update it.

**Push access (2026-12-16):** Raza's token gets a 403, no write access. Until that is fixed, Raza's commits go up with Shahmeer's next push, as `commit-rules.md` allows. The author stays Raza.

If a push is rejected because a teammate pushed first: fetch, rebase, rerun the checks, push again. Never force-push.

**The baseline has one urgent part.** The rules that ignore the token scripts are in `.gitignore`, but that change isn't committed yet. A fresh clone or a discarded change would leave the token files open to being committed. That is why B1 comes first.

**Honest attribution.** `commit-rules.md` says work by or for a person is committed as that person, and the project brief says not to credit one person's work to another. The author column is therefore a proposal: each person takes ownership of their steps, reviews and tests them before the commit, and the team swaps rows where someone else did the work. The balance is kept by sharing out the steps, not by relabelling or splitting commits.

Fixes found later go to the person who owns that step. If the difference grows beyond two commits, rebalance the remaining steps.

## 7. Tracker

Before this work each has one commit, both from the push test on 2026-12-16.

| Step | Author | Commit | Date | Tested on | Raza : Shahmeer |
|---|---|---|---|---|---|
| start | – | `c3e602b`, `ef50ca9` | 2026-12-16 | – | 1 : 1 |
| B1 | Raza | `2b00432` | 2026-12-16 | – | 2 : 1 |
| B2 | Shahmeer | `2da04e3` | 2026-12-16 | unit tests, APK build | 2 : 2 |
| B3 | Raza | `4fcc0e1` | 2026-12-16 | unit tests, snapshots, APK build | 3 : 2 |
| B4 | Shahmeer | `ba1f44f` | 2026-12-16 | unit tests, snapshots, APK permissions | 3 : 3 |
| 1 | Raza | `d59ebe6` | 2026-12-16 | unit tests, snapshots, emulator | 4 : 3 |
| 2 | Shahmeer | `955c2b2` | 2026-12-16 | unit tests, snapshots, both APKs, emulator | 4 : 4 |
| 3 | Raza | `14c81ec` | 2026-12-16 | unit tests, snapshots, both APKs, emulator with golden models; phone still open | 5 : 4 |
| 4 | Shahmeer | `face982` | 2026-12-16 | unit tests, snapshots, both APKs, emulator | 5 : 5 |
| 5 | Raza | `d620892` | 2026-12-16 | unit tests, snapshots; app on a device still open | 6 : 5 |
| 6 | Shahmeer | filled in with step 7 | 2026-12-16 | unit tests, snapshots, both APKs; phone test by the user open | 6 : 6 |
| 7 | Raza | | | | |
| 8 | Shahmeer | | | | |
| 9 | Raza | | | | |
| 10 | Shahmeer | | | | |
| 11 | Raza | | | | |
| 12 | Shahmeer | | | | |

## 8. Risks

| Risk | Plan |
|---|---|
| Unsupported movements can still count, because the model has no "other" class | The check in step 6 only stops clearly different exercises. Measured in §4C. Retraining is a separate decision |
| Counting on real people is worse than on clips | Measured in §4B from step 5 on, not only at the end |
| "Knee bend no support" and "with support" look alike | Since step 6 the selection decides, and the two count the same way |
| Skeleton trails fast movements | Measure in step 7, then the options in plan 03 §4 |
| A patient lying down doesn't fit a portrait picture | New camera area in step 7, checked on the phone |
| Room and KSP versions don't match Kotlin 2.0.21 | Build check first thing in step 2 |
| Built-in exercise instructions without a clinician | None are written. They are added when a physiotherapist has written or approved them |
| The starter plan is mistaken for a prescription | Labelled on Today; low dose from the dataset protocol; replaced when real plans exist |
