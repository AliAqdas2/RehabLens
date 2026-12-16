# 01: Audit and design system

**Status:** planning, not started · **Date:** 2026-12-16
**Read next:** [02 Screens and navigation](02_SCREENS_AND_NAVIGATION.md) · [03 Live session](03_LIVE_SESSION.md) · [04 Local data](04_LOCAL_DATA.md) · [05 Execution, testing and commits](05_EXECUTION_TESTING_COMMITS.md)
**Visual reference:** [RehabLens — Mobile App Screens.html](<RehabLens — Mobile App Screens.html>), four 390×844 artboards: Today, Live session, Session summary, Progress. These plans call it "the reference".

Paths below are relative to `mobile/android/` unless they start with `plans/`, `mobile/` or `artifacts/`. `app/…/` means `app/src/main/kotlin/com/rehablens/app/`, and `core/…/` means `core/src/main/kotlin/com/rehablens/core/`.

---

## 1. What exists today

Native Android: Kotlin 2.0.21, AGP 8.7.3, Compose BOM 2024.10.01, CameraX 1.4.1, MediaPipe Tasks 0.10.32, LiteRT 1.4.0, minSdk 26, portrait.

| Part | Where | Role |
|---|---|---|
| `:core` | pure JVM | features, decision rule, counters, cues, live session engine |
| `:ml` | Android library | `PoseEngine` (MediaPipe), `OnDeviceModels` (recognizer and angle TFLite) |
| `:app` | Compose | two activities, described below |

**The app has two separate live experiences:**

| | Old: the landing screen | New: guided session |
|---|---|---|
| Entry | `MainActivity`, so it opens first | `live/LiveSessionActivity`, behind a "Start guided session" button |
| UI | `ui/LiveScreen.kt` | `live/LiveSessionScreen.kt`, `live/SessionOverlay.kt` |
| Camera | `session/AnalysisPipeline.kt` | `live/CameraPoseSource.kt` |
| Logic | `core/…/session/SessionLogic.kt` | `core/…/live/LiveSessionEngine.kt`, `ExerciseTracker.kt` |
| Style | navy, mint, bordered cards, default font | reference's dark palette, Inter |
| Saves | nothing | one JSON file per session |

There is no Today, Exercises, Progress or Care team screen, no navigation, no prescription and no visible history.

**Git state:** the guided session, its tests and the replay clips are uncommitted on `master`. They must be committed as a baseline before the redesign (plan 05, steps B1–B4).

## 2. What is wrong

### User experience

| # | Problem | Cause in code | Fixed in step |
|---|---|---|---|
| U1 | The app opens on a developer demo: camera in a small card, stacked bordered cards, an amber "Experimental" label, a level readout such as "Level OK · 4° / 30°". | `MainActivity` renders `LiveScreen` | 3, 10 |
| U2 | Two live screens with different looks and different counting. | both paths above | 10 |
| U3 | The camera and models start as soon as the app opens. | `MainActivity.onCreate` → `startPipeline()` | 3 |
| U4 | Start does not lead to the session. It opens a text-only setup form first. | `SetupPane` in `LiveSessionActivity` | 3 |
| U5 | The skeleton is drawn from the first frame and the guide can appear before any rep is done. Required: nothing until the first completed rep. | `LiveSessionEngine.publish()`, countdown branch of `onFrame()` | 5 |
| U6 | The camera fills the whole screen behind the opaque bottom panel, so feet can be hidden. On the S23+ (384×832 dp) only about 62% of the camera's width is visible, so a lying patient's head and feet can be off screen although the model sees them. | `PreviewView` `FILL_CENTER` over the full screen | 7 |
| U7 | The summary is a placeholder text list. | `SummaryPane` ("stand-in" in its own comment) | 8 |
| U8 | Dialogs and the settings sheet use Material defaults, not the app's style. | `AlertDialog`, `ModalBottomSheet` in `LiveSessionActivity` | 1, 7 |
| U9 | Opening the app flashes a dark blue window. | `res/values/themes.xml` | 1 |

### Behaviour

| # | Problem | Fixed in step |
|---|---|---|
| F1 | The countdown is 3 s, but the patient has to walk 2 m away and sit or lie down. Those movements enter the 20 s catch-up history and can be counted as reps. | 5 |
| F2 | An unsupported movement is still given one of the 16 names, because the model has no "other" class. Only a missing body and low confidence are handled. | 6 |
| F3 | The recognizer's side and posture outputs are computed and then ignored by the live engine. | 6 |
| F4 | The counter reports a rep that turned back early (`completeReturn = false`), and the session counts it. | 5 |
| F5 | One target (reps × sets) applies to the whole session, whatever exercise is done. | 5 |
| F6 | Results are saved only at the end, so a crash loses the session. Nothing reads the files back. | 2, 8 |
| F7 | Debug replays are saved like real sessions. | 8 |
| F8 | `installBundleFromAssets` skips files that already exist, so an app update with a new model bundle would keep the old catalog and policy while TFLite loads the new models from assets. | 3 |
| F9 | The old `SessionLogic` does not unwrap arm directions, does not ignore near-vertical ones, and drops the count when confidence is briefly low. | 10 (removed) |

### Must be preserved

- The frozen bundle `artifacts/final_mp_v1/` and the golden parity tests (`GoldenParityTest`, `GoldenModelsTest`).
- 15 Hz sampling of raw world landmarks; smoothing is for drawing only.
- Catch-up counting, the 3 s rule before switching exercise, and separate counts per exercise.
- Abstaining when the phone leans over 30°, when the limb isn't visible, or in poor tracking.
- No cue, range or guide when the start position isn't known.
- Pause, rest timer, spoken cues, front/rear camera, auto-pause in the background, the one-time notice, and "End session?".
- From the old screen: front/rear switch, debug readout (fps, pose time, probability) and the info text on capability labels. They move; they are not dropped (plan 02 §6).
- No `INTERNET` permission, no stored video or landmarks, `OfflineTest`.
- The replay launcher in debug builds.

## 3. What the model supports

Read from `artifacts/final_mp_v1/catalog_v1.json`, `feature_spec.json` and `policy_mvp_v1.json`. The app must keep reading these through `exercisesFrom(bundle)` and never hard-code a list.

`recognizer.tflite`: input `[1, 64, 77]` (4.3 s at 15 Hz), outputs 16 classes, 2 sides and 3 postures.

| Left / right ID | Exercise | Posture | Counted from | Angle and range shown |
|---|---|---|---|---|
| 01 / 05 | Knee bend no support | seated | knee angle model | yes |
| 02 / 06 | Knee bend with support | seated | knee angle model | yes |
| 03 / 07 | Lift extended leg | supine | thigh angle model | yes |
| 04 / 08 | Knee bend bed support | supine | knee angle model | yes |
| 09 / 13 | Shoulder flexion | seated | upper-arm angle model | yes |
| 10 / 14 | Horizontal weighted openings | standing | upper-arm direction | no, diagnostic only |
| 11 / 15 | External rotation elastic | standing | forearm direction | no, diagnostic only |
| 12 / 16 | Circular pendulum | standing | full wrist circles | no, diagnostic only |

The reference's "Mini squat", "Heel slide" and "Straight leg raise" are sample text. They must not appear in the app.

**Measured quality** ([`documentation/mediapipe_results_v1.md`](../../documentation/mediapipe_results_v1.md) §B, cross-validation on 16 training subjects, no real users):
- The recognizer is right on about 89% of clips and takes a median of 5.1 s to decide.
- Mean angle error is 6.9° on the shown exercises.
- Counting gave exactly 4 reps in 67.6% of clips without the recognition delay, and 5.5% with it. Catch-up counting was added to fix that. Its effect has **not** been measured on the dataset.
- All 16 counters are labelled "Experimental". No rejection rate for unsupported movements exists.

So the plans treat accuracy on real people as something to measure (plan 05 §4), not as given.

## 4. Where the app must differ from the reference

| Reference shows | Problem | What we do |
|---|---|---|
| Average form 90%, form % per exercise | No form labels exist, so any percentage would be invented. | Show the measured range where allowed, and the number of tips. |
| "Target 60–70°" | The bundle has typical ranges, not clinical targets. | Label it "typical". No goal is shown until a real plan can provide one. |
| "Push your right knee out over your toes" | The models don't measure knee drift. | Use the four measured tips in `cue_text_v1.json`. |
| "Send to Dr. Okafor" | No backend and no internet permission. | "Done". The session is stored on the phone. |
| ACL reconstruction, week 6 of 12, therapist name and note | There is no source for this data. | Optional details in Care team (plan 02 §6). Empty fields are not shown. |
| "Front view" / "Side view" per exercise | The bundle has no camera advice per exercise. | Show posture (seated, lying, standing), which is in the catalog. |

## 5. Design system (step 1)

Values come from the reference's own CSS. Light screens are Today, Exercises, Progress, Care team and Summary. Only the live session is dark.

**Colours**

| Token | Light | Live (dark) |
|---|---|---|
| background | `#F4F2EE` | `#0F1416` |
| text | `#16181A` | `#FFFFFF` |
| secondary text | `#5B6168` | `#AEB6BB` |
| divider | `#DAD6CE` | `#232C2F` |
| control outline | `#C9C4BA` | white 28% |
| accent | `#0B6E5F` | zone `#1F6F63`, skeleton `#3FD0B8` |
| attention | `#8A4F00` | `#F5A524`, only ever "fix this" |
| panel | none | `#111719` |

**Type:** Inter in `res/font`. Regular was added in step 1, because the reference uses it for body text. Numbers use tabular figures.

| Style | Size / line / weight |
|---|---|
| Screen title | 28 / 34 / 700, −0.01 em |
| Row title | 16 / 22 / 600 |
| Body | 14 / 20 / 400, live 500 |
| Secondary | 13 / 18 / 400, live 500 |
| Label | 13 / 18 / 600 |
| Tab label | 11 / 500, active 600 |
| Big stat | 36 / 40 / 700 and 44 / 48 / 700 |
| Live rep count | 80 / 80 / 700, −0.02 em |

**Layout rules**
- 24 dp side margins. Rows have 14 dp vertical padding and a 1 dp divider. Structure comes from dividers and spacing, **not cards**.
- Primary button: 52 dp high, radius 10, full width, one per screen. Touch targets are at least 48 dp (44 dp for the live session's two round buttons, as drawn).
- No gradients, shadows, illustrations, emoji or decorative icons. Icons are the reference's 1.6 px line icons.
- Layouts must work from 360×640 to 412×915 dp and at 1.3× font size: the content scrolls, and the primary action stays reachable.
- Colour never carries meaning alone. Every state also has words or a shape.

**Files**

| File | Change |
|---|---|
| `app/…/design/Theme.kt`, `Type.kt` | New. Light and live colours, type, Material scheme for dialogs, sheets and text fields |
| `app/…/design/Components.kt` | New: `PrimaryButton`, `SecondaryButton`, `ListRow`, `Segmented`, `BottomTabs`, `Stat`, `WeekDots`, `AppDialog` |
| `app/…/live/SessionTheme.kt` | Removed. Its values move into `design/`, and the live screen looks the same afterwards |
| `res/values/themes.xml`, `AndroidManifest.xml` | Light window for the app, dark for the live session (fixes U9). `MainActivity` keeps the dark window until step 3 replaces its dark screen |

**Accepted when**
- [x] Every colour and text style used in `app/…/` comes from `design/`. A search for `Color(0x` outside it finds only the old `LiveScreen.kt` and `MainActivity.kt`, which later steps replace.
- [x] Existing live session snapshots are unchanged, apart from dialogs. Measured: `setup` and `done` got the reference's title letter spacing, and the button label in `set_complete` moved by about a pixel. `paused` and `last_set_complete` differ by at most 1/255 in colour, which is not visible. The other 13 are identical at both sizes.
- [x] Each component has a snapshot at 390×844 and at 360×640 with 1.3× font.

## 6. Decisions (answered 2026-12-16)

| # | Question | Decision |
|---|---|---|
| D1 | Where does "today's prescription" come from without a backend? | **Not from the patient yet.** The app ships a read-only starter plan (plan 02 §3). A plan editor comes later. |
| D2 | Before the first rep, is the patient's own tracked skeleton hidden too? | **Yes**, both it and the guide. A small text status says whether the person is visible. |
| D3 | Does a rep that turns back early count? | **No.** It triggers the "Didn't return fully" tip and is stored separately. |
| D4 | Measured range instead of the reference's form %? | **Yes.** |
| D5 | Is the author split in plan 05 §1 right? | **Yes.** |

Not asked directly, so still assumptions: a supported exercise outside today's plan is counted and saved as an extra, and the old landing camera screen is removed in step 10 once its functions have moved.
