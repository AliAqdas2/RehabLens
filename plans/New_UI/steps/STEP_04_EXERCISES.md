# Step 4: Exercises list and detail

**Author:** Shahmeer · **Plan:** [02 §3](../02_SCREENS_AND_NAVIGATION.md) · **Needs:** step 3
**Goal:** patients can see which exercises the app knows and what it measures for each. Read-only.

## Tasks

1. **`core/…/program/ExerciseInfo.kt`:** the model's 16 classes as 8 exercises with a left and a right side, all from `exercisesFrom(bundle)`. Typical movement (10th to 90th percentile) only where the angle is shown; typical time per rep (median) where the policy has one. Plus the latest saved result of an exercise.
2. **List:** grouped by posture in the model's order, plain rows, with what is measured.
3. **Detail:** posture, what the app measures, phone placement, typical values per side, the dose in the current plan, the last result once there is one. Opened from the list and from a row on Today. No tabs; a Back button at the top.
4. **Shared pieces:** `ScreenTitle`, `Section` and the "files can't be read" message move from Today to `design/`, so both screens use the same ones.

**Wording**
- The app has no movement instructions and says so. None are made up.
- Typical values are labelled "typical in our recordings" and "not a goal".
- Until step 6 an unsupported movement can still get a name, so the list doesn't promise that nothing else is counted.

Not in this step: changing the plan, search, pictures or videos of the movements.

## Tests

- The list equals the catalog: same 8 names, same postures, both sides.
- No degrees for IDs 10, 11, 12, 14, 15 and 16, in the data and on all 8 detail screens.
- The only thing to press on a detail screen is Back.
- Snapshots at 390×844, and at 360×640 with 1.3× font: list, an exercise with an angle, the pendulum, an exercise with a last result.
- Navigation: list → detail → Back → list; Today row → detail → Back → Today.

## Done when

- [x] Step 4 boxes in plan 02 §3 are ticked.
- [x] Existing snapshots are unchanged.

`feat(exercises): add exercise list and details`
