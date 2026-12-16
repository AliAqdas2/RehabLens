# Step 3: Navigation and Today

**Author:** Raza · **Plan:** [02 §1–3](../02_SCREENS_AND_NAVIGATION.md) · **Needs:** steps 1 and 2
**Goal:** the app opens on Today, and Start session opens the live camera directly.

## Tasks

1. **Bundle loading:** `installBundleFromAssets` refreshes its copies when the app version or `SHA256SUMS` changes, and is loaded once by `AppContainer`, off the main thread.
2. **Starter plan:** `assets/starter_plan.json`, a loader that checks it against the catalog, and a copy into `plan_item`.
3. **Rules in `core/…/program/`:** due today, next planned day, completion of an item (either side), week status and estimated minutes. All take the date as input.
4. **Navigation:** add navigation-compose. Rewrite `MainActivity` with the theme, the four tabs and the graph. Remove its camera, permission and pipeline code, and its temporary `Theme.RehabLens.Live` in the manifest.
5. **Today:** `TodayViewModel` and `TodayScreen` with the five states of plan 02 §2, including the "Starter plan" line. Refresh on resume and at midnight.
6. **Direct start:** remove `SetupPane`. `LiveSessionActivity` asks for the camera at once. If that is refused, its existing explanation is shown.
7. **Exercises, Progress and Care team** are built in steps 4, 9 and 10. Until then each tab shows its title and one plain sentence. No sample data. Don't hand out a build to users in this state.
8. **Old camera screen:** move it into its own activity in `src/debug`, opened from the replay launcher.

## Tests

- Unit tests for every rule in task 3: week boundaries, time-zone change, rest day, all done.
- Starter plan: every entry exists in the catalog; broken file gives "No plan for today", not a crash.
- Bundle refresh: an old copy is replaced when the checksum file differs.
- Snapshots of the five states at both sizes.
- Navigation test: launch shows Today, tabs switch, back goes to Today, Start opens `LiveSessionActivity`.
- Phone (ask the owner first): cold start, camera off on Today, permission allow and deny, start, end, return to Today.

## Done when

- [x] Acceptance boxes in plan 02 §2 are ticked.
- [x] Old camera screen still works in debug builds.
- [x] Regression list in plan 05 §5 passes on the emulator, with one replay played in the app and all 16 clips in unit tests.
- [ ] Phone check from the list above. Needs the phone owner's permission.

`feat(app): open on today screen and start sessions directly`
