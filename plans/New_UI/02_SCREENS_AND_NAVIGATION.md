# 02: Screens and navigation

**Status:** steps 3 and 4 done, others not started · **Steps:** 3, 4, 8, 9, 10 · **Depends on:** [01](01_AUDIT_AND_DESIGN_SYSTEM.md) (design system), [04](04_LOCAL_DATA.md) (data)

## 1. Navigation

```
App launch ─► Today (default tab)
               ├─ Start session ─────────► Live session ─► Summary ─► Today
               ├─ planned exercise ──────► Exercise detail
               └─ tabs: Today · Exercises · Progress · Care team
Exercises ─► Exercise detail ─► Start this exercise ─► Live session
Progress  ─► Session detail
Care team ─► Edit details · Settings · About RehabLens
```

- `MainActivity` hosts the four tabs and their detail screens with **navigation-compose**. This is one new dependency. Its version must match Compose BOM 2024.10.01 (2.8.x). It saves us from hand-writing back stacks and state restoring.
- `LiveSessionActivity` stays a separate activity. It already owns the camera lifecycle, the dark window and keep-screen-on, and it keeps the camera out of the rest of the app.
- Summary is shown at the end of `LiveSessionActivity`. "Done" finishes the activity and returns to Today, which refreshes from the database.
- Back on a non-Today tab goes to Today. Back on Today leaves the app. Back in the live session asks "End session?" as now.
- The four tabs appear only on the four top-level screens. They are part of those screens, not around the navigation: otherwise opening a detail resizes the list being left and loses its scroll position.

**Code layout**

| File | Content |
|---|---|
| `app/…/MainActivity.kt` | Rewritten: theme, navigation graph, tabs. No camera, no models |
| `app/…/today/TodayScreen.kt`, `TodayViewModel.kt` | Step 3 |
| `app/…/exercises/` | List and detail (step 4) |
| `app/…/summary/SummaryScreen.kt` | Step 8, replaces `SummaryPane` |
| `app/…/progress/` | Progress and session detail (step 9) |
| `app/…/care/` | Care team, settings, about (step 10) |
| `core/…/program/` | Pure rules without Android: what is due on a date, completion, week status, estimated time |

Screens take plain state and callbacks, like `LiveSessionScreen` does, so they can be snapshot-tested without a database.

## 2. Today (step 3)

Follows the reference's Today artboard, top to bottom:

| Element | Source | When missing |
|---|---|---|
| "Wednesday 16 Dec · Week 6 of 12" | device date; program start and length if entered | date only |
| Title "Today's session" | fixed | "Rest day" when nothing is planned today |
| "Left knee · ACL reconstruction · Dr. …" | user's own entries | line hidden |
| One row per planned exercise: name and side, "3 sets × 12 reps", posture on the right | plan items due today (starter plan), names from the catalog | empty state below |
| Row progress: "1 of 3 sets", then a check and "Done" | today's saved sets | not started: no progress text |
| "About 14 minutes. Prop your phone 2 m away so your whole body is in frame." | time estimated from reps × typical rep duration in the policy (3 s per pendulum circle, where the policy has none) plus rest | – |
| **Start session**, fixed above the tabs so a long plan never hides it | opens the live session directly, with the plan in order | changes with the state, see below |
| "This week · 1 of 5 sessions" and seven day dots | schedule and saved sessions | hidden without a plan |
| "Starter plan. Not prescribed by a physiotherapist.", under the title so it is always seen | shown while the starter plan is in use | – |
| "Next: Friday, 3 exercises", on rest days and when done | schedule | hidden if none |
| "Note from Dr. …" | note the user typed in | hidden |

**States**

| State | Title | Button |
|---|---|---|
| Plan file empty or unreadable | "No plan for today" | "Choose an exercise", opens the Exercises tab. Exercises are counted without a target |
| Planned, not started | "Today's session" | Start session |
| Partly done | "Today's session", rows show progress | Continue session |
| All done | "Done for today" with reps done today | "Start again" as secondary, repeats the whole plan |
| Rest day | "Rest day", with the next planned day | "Choose an exercise" as secondary |

Start opens `LiveSessionActivity` at once: no form in between. The remaining planned sets go with it (plan 03 §4). Camera permission and the one-time notice are asked there, over the live screen.

**Not complete until later steps:** Row progress and the week dots need saved sessions, so they fill in from step 8. Until then those parts are hidden, not faked:
- Step 8 removes `.copy(week = null)` in `TodayViewModel`, which shows the week.
- A day counts as done in the week when at least one set was saved on it.

**Also in this step**
- `SetupPane` is removed. A patient can't change the targets for now (decision D1).
- The camera and TFLite models no longer start with the app (U3).
- Catalog, policy and cue text load on a background thread. `installBundleFromAssets` refreshes its copies when the app version or `SHA256SUMS` changes (F8). Add a test.
- The old `LiveScreen` stays reachable in debug builds only, until step 10.

**Accepted when**
- [x] A cold start shows Today. The system's camera indicator stays off.
- [x] Start session opens the live session in one tap.
- [x] Every value on the screen comes from the database, the catalog, the policy or the clock. No sample names or numbers.
- [x] All five states have snapshots at 390×844, and at 360×640 with 1.3× font.
- [x] Changing the date, time zone or midnight passing while open updates "today" correctly (unit tests on `core/…/program` with a fixed clock, plus resume handling).

## 3. Starter plan (step 3) and Exercises (step 4)

**Starter plan (step 3).** Patients can't enter a plan yet (D1) and there is no backend, so Today reads `app/src/main/assets/starter_plan.json`.
- First content: all 8 exercises, 1 set × 4 reps, 30 s rest, every day. 4 reps is our dataset's recording protocol, **not a clinical dose**. The team can change the file; changing it needs an app build.
- Items name the exercise, not a side. Either side that does the reps counts towards the item.
- On load, every name is checked against the catalog. An unknown exercise is an error in tests, never shown.
- Today shows the "Starter plan" line for as long as it is in use.
- It is copied into the `plan_item` table, so a plan editor or a physiotherapist's plan can replace it later without changing Today or the live session.

**Exercises (step 4), read-only.** Step 6 added "Start this exercise", which counts only that exercise: its open sets today, or without a target.
- *List:* the 8 exercises from `exercisesFrom(bundle)`, grouped by posture, as plain rows. No search and no other exercise.
- *Detail:*
  - name, posture, and what the app measures: "Counts reps and measures your knee angle" or "Counts reps only";
  - phone placement (2 m away, upright, whole limb visible);
  - typical range and duration from the policy, labelled "typical in our recordings";
  - sets and reps in the current plan, and the last result once there is one.

The catalog has **no instructions on how to perform the movement**. We must not make them up. Built-in instructions need a physiotherapist to write or approve them first.

**Later, not in these steps:** the plan editor (side, sets, reps, weekdays, goal, the physiotherapist's instructions).

**Accepted when (step 4)**
- [x] The list equals the catalog. A test compares them.
- [x] No degrees appear for IDs 10, 11, 12, 14, 15 and 16.
- [x] Nothing on these screens can change the plan.

## 4. Summary (step 8)

Follows the reference's Summary artboard:
- "Today · 14 min 20 s", and the title "Session complete" or "Session ended early";
- two stats: reps counted "36 of 36", and sets done "6 of 6" in place of "Average form";
- table: exercise and side, reps done/planned, and median range per exercise ("–" where the angle isn't shown);
- "What we noticed": built only from saved tips, for example "Smaller range than typical on 3 of 12 reps". Hidden when there were none. No diagnosis, no praise for "correct form";
- "How do you feel now?": None, Mild, Moderate, Severe. Optional, saved with the session;
- **Done**.

If the counter label is "Experimental", one line under the table says "Rep counts are experimental", with a link to About. It isn't repeated on each row.

**Accepted when**
- [ ] The numbers equal what is in the database (tested with a session played by the engine).
- [ ] Empty, ended-early, one-exercise and five-exercise sessions have snapshots.
- [ ] Nothing offers to send data anywhere.

## 5. Progress and session history (step 9)

**Progress**
- A selector for the exercises that have saved data.
- **Range over time** for exercises with a shown angle: the median of each rep's end angle per week, drawn as in the reference, without its goal line until plans have goals.
  - "+12° since week 1" appears only if the change is larger than 7°, the model's mean error. Below that: "No clear change yet".
- **Reps and sessions over time** for the counted-only exercises. They get no angle chart.
- "Sessions, last 14 days: 11 of 12 planned".
- Recent sessions, opening the session detail (same content as Summary, read-only, with delete).

With no data yet: "Your progress appears here after your first session". No sample chart.

**Accepted when**
- [ ] Calculations are unit-tested in `core/…/program`: one session, gaps between weeks, week and year boundaries, a changed starter plan.
- [ ] The chart has a text description with its first and last value.
- [ ] The six diagnostic-only exercises never show degrees.

## 6. Care team, settings and about (step 10)

The reference has the tab but no artboard, so it follows the Today screen's row style.

- **Care team:** physiotherapist's name, phone (opens the dialer, needs no permission), note, condition, program start date and length. All optional, entered by the user. No messages, no sharing.
- **Settings:** spoken cues, front camera, delete all my data (with confirmation).
- **About:** what is measured, what "Experimental" means, level-phone advice, "Not a medical device". This is the text now in `InfoDialog`.

**Moving the old screen's functions**

| Old `LiveScreen` function | New place |
|---|---|
| Exercise, side, angle, reps, tip, tilt warning | Live session (already there) |
| Posture chip | Exercise detail; shown on Today's rows |
| Front/rear camera | Live session settings, app settings |
| Debug readout | Live session, debug builds only (step 7) |
| Info dialog | About |
| q05–q95 angle interval | Debug readout. The patient sees one number plus the typical range |

Then delete `src/debug/…/old/` with its strings and manifest entry (`toUprightBitmap` already moved to `CameraPoseSource.kt` in step 3), `SessionLogic`, and `OnDeviceModels.run` with the types only it uses. `PoseSample` stays, because `PoseEngine` uses it.

**Accepted when**
- [ ] Every row in the table above was checked on the phone **before** the deletion.
- [ ] Golden parity tests still pass, and no unused strings or code remain.
- [ ] "Delete all my data" leaves the app as after a first install. A test checks the tables are empty.
