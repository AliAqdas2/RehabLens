# 04: Local data

**Status:** step 2 done, step 8 not started · **Steps:** 2 (foundation), 8 (saving sessions) · **Depends on:** [01](01_AUDIT_AND_DESIGN_SYSTEM.md)

## 1. What exists

| Data | Where | Problem |
|---|---|---|
| Finished session | `filesDir/sessions/<endMs>.json`, written by `saveResult` | never read; written only at the end; replays mixed in; no start time |
| Spoken cues, camera, notice, last setup | `SharedPreferences("live_session")` in `SessionSettings` | fine as it is |
| Patient, plan, schedule, pain rating | nowhere | missing |

`allowBackup="false"` is set, so data disappears when the app is uninstalled. Keep that, since this is health data, and say it in About.

## 2. Choice: Room for data, SharedPreferences for settings

Sessions, sets, reps and plan items are related. They are queried by date and exercise, must be written safely while the camera runs, and will need schema changes. Room gives transactions, migrations and observable queries. JSON files would need all of that by hand.

- New dependencies: `androidx.room` 2.7.2 (runtime, ktx, compiler) and KSP 2.0.21-1.0.28. The pair builds with Kotlin 2.0.21.
- Four settings don't justify DataStore. `SessionSettings` stays, minus the plan values.
- No backend, no sync, no accounts.

## 3. Tables

IDs are random UUID strings created on the phone, and rows carry `updatedAtMs`. That is all a later sync needs for now. No unused sync columns.

| Table | Columns |
|---|---|
| `profile` (one row) | condition, programStart, programWeeks, therapistName, therapistPhone, therapistNote, updatedAtMs |
| `plan_item` | id, exerciseName, side?, sets, reps, restSec, weekdays (bit mask), position, archived, createdAtMs, updatedAtMs |
| `session` | id, startedAtMs, endedAtMs?, localDate, status (`IN_PROGRESS`, `COMPLETED`, `ENDED_EARLY`), feeling?, bundleId, updatedAtMs |
| `session_target` | sessionId, planItemId, position, exerciseName, side?, sets, reps |
| `exercise_set` | id, sessionId, planItemId?, exerciseId, setIndex, targetReps?, incompleteReps, startedAtMs, endedAtMs |
| `rep` | setId, repIndex, durationS, rangeDeg?, endAngleDeg? |
| `set_cue` | setId, cueId, count |

- `session_target` copies the plan at the start. A later change to the plan never changes history.
- In a plan, `side` is empty when either side counts. Starter plan rows are refreshed when the file changes.
- `exerciseId` is the model's ID ("01"…"16"). Names and sides come from the catalog, so there is one source. Unknown IDs are rejected on write. `bundleId` records which model produced the result.
- `localDate` is stored because "today" depends on the time zone at the time. Dates are stored as epoch days, so they sort as numbers.
- `rangeDeg` is the amount of movement. `endAngleDeg` is the angle at the end of the rep, in display degrees. Progress needs it, and `RepResult` doesn't have it yet. It comes from `RepEvent.peak` through `toDisplay`. Both are null when the start wasn't known or the angle is diagnostic only.
- **Never stored:** images, video, landmarks, model windows.

## 4. Structure

```
Screens ─► ViewModels ─► ProgramRepository, SessionRepository, ProfileRepository  (interfaces)
                                        └─ Room implementations in app/…/data/
Rules (due today, completion, weeks, progress values): core/…/program/, pure Kotlin
```

- The interfaces use plain Kotlin types, not Room entities. A synced version can replace the Room classes later without touching screens or rules.
- One small `AppContainer` in `RehabLensApp` creates the database and repositories. No dependency-injection framework.
- Reads are `Flow`s, so Today and Progress update by themselves. All access is off the main thread and never runs on the pose thread.

## 5. Saving a session (step 8)

| Moment | Write |
|---|---|
| Session starts | `session` as `IN_PROGRESS`, plus `session_target` |
| Set ends, completed or ended early | one transaction: `exercise_set`, its `rep`s and `set_cue`s |
| Session ends | `endedAtMs` and status |
| "How do you feel now?" | `feeling` |

- After a crash or if Android kills the app, the next launch closes any `IN_PROGRESS` session as `ENDED_EARLY` with the sets it has. A session without sets is deleted. At most the current set is lost.
- The engine must hand over each finished set when it ends. Today it returns everything at the end (`result()`). Use a callback or flow, not a database reference inside `:core`.
- A failed write shows "This session couldn't be saved" with Retry. It is never ignored.
- Replays (debug) use an in-memory repository, so they never reach the history (F7).

**Importing the old files** (`OldSessionImporter`, written and tested in step 2, not called yet). They only know when the session ended, so an imported session starts and ends at that moment. Screens must not show a duration for it.

On first launch with the database, read `files/sessions/*.json` in one transaction, then delete each file that was imported. Files that can't be read are left in place and logged. The old files can't tell replays from real sessions. They only exist on development phones, so **ask before importing on the team's phone**, or simply clear them there.

## 6. Accepted when

**Step 2**
- [x] Tests for each repository: write, read back, update, delete, unknown exercise ID rejected, rollback on failure.
- [x] The exported schema JSON is committed, and a migration test exists from version 1 on. A schema file that is already on `master` is never edited: change the version instead.
- [x] Import test: valid file, broken file, second run imports nothing twice.
- [x] `OfflineTest` still passes. No new permissions.

**Step 8**
- [ ] A session played through the engine is equal to what is read back from the database.
- [ ] Killing the app mid-session on the phone keeps all finished sets, and Today shows them.
- [ ] Restarting the phone keeps the profile, plan, sessions, reps and settings.
- [ ] Frame rate doesn't drop when a set is saved.
