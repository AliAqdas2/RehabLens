# Step 2: Local data

**Author:** Shahmeer · **Plan:** [04](../04_LOCAL_DATA.md) · **Needs:** step B
**Goal:** a tested on-device database. No screen uses it yet.

## Tasks

1. **Build check first.** Add KSP for Kotlin 2.0.21 and Room. Build an empty database before writing the rest. If no compatible pair works, stop and update plan 04.
2. **`data/db/`:** entities for the seven tables, DAOs, `RehabDatabase` version 1 with schema export. Foreign keys delete sets, reps and tips with their session.
3. **Interfaces:** `ProgramRepository`, `SessionRepository` and `ProfileRepository` with plain Kotlin types in `core/…/program/`. Room versions go in `app/…/data/`.
4. **`AppContainer`** in `RehabLensApp`: opens the database lazily, off the main thread.
5. **Clean-up of unfinished sessions:** `closeUnfinished()` as in plan 04 §5. Called from step 8 on.
6. **Old JSON files:** write the importer and its tests, but don't call it from the app yet. Step 8 turns it on after the phone's owner has agreed.

Not in this step: saving live sessions, the starter plan, any UI.

## Tests

- Repositories, on an in-memory database under Robolectric: write, read back, update, delete, unknown exercise ID rejected, a failed transaction leaves nothing behind.
- `closeUnfinished()`: with sets, without sets, nothing to do.
- Importer: valid file, broken file, run twice.
- Schema test that opens version 1. Later versions add their migration to it.
- `OfflineTest` still passes.

## Done when

- [ ] Step 2 boxes in plan 04 §6 are ticked.
- [ ] The exported schema is committed.
- [ ] The app behaves exactly as before.

`feat(data): add local database for plans, sessions and reps`
