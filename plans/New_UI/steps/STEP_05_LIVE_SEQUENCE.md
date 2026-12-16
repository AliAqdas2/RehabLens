# Step 5: Live session sequence and targets

**Author:** Raza · **Plan:** [03 §2](../03_LIVE_SESSION.md) · **Needs:** step 4
**Goal:** the session waits for the person, shows the skeleton only after the first full rep, and counts towards the patient's own plan.

Features, models, policy values, `RepCounter` and `CircleCounter` don't change.

## Tasks

1. **States** (`core/…/live/Model.kt`): `GET_READY`, `DETECTING`, `COUNTING` and `GUIDED` replace `COUNTDOWN` and `TRACKING`. `PAUSED`, `LOST_BODY`, `SET_COMPLETE` and `DONE` stay.
2. **`ReadyCheck.kt`:** a working limb is visible and the direction of every visible trunk and limb segment stays within 5° for 1 s. After 10 s of seeing a person who isn't still, continue anyway. Samples from before that moment are never counted.
3. **Overlay gate** in `LiveSessionEngine`: until an exercise has its first complete rep, the overlay frame is empty and no angle is given out. Remembered per exercise for the session.
4. **Incomplete reps** don't raise the count or unlock anything. They raise the existing tip for every exercise, not only those with an angle, and are stored as `incompleteReps`.
5. **Late start** in `ExerciseTracker`: if the start position wasn't known, 3 s of stillness sets it and the next movement sets the direction.
6. **Targets:** `SessionPlan` becomes the list of today's planned exercises with the sets already done. The recognizer still decides the exercise. `sessionPlan()` in `core/…/program/` builds it from the saved plan and sessions.
7. **App:** the session reads the plan from the database, makes a short sound when it is ready, and says what it is waiting for in each state. The rest names the next exercise, and the results show target, extra and incomplete reps. Today says that exercises without a plan are counted without a target.
8. **New synthetic clip** `walk-in-01`: walk in, sit down, rest, four reps.

**Decided while building**

| Plan 03 said | Done instead | Why |
|---|---|---|
| Learn a late start from 1.5 s of stillness, only while the counter is between reps | 3 s, at any time, without touching the counter's own state | Someone who started at the far end has the counter running backwards: at their real start position it is never "between reps". Normal turning points already last about 1 s |
| Sets that are done show "Not in today's plan" | "Planned sets done" | The exercise is in the plan, so the other text would be wrong |
| An unfinished set of another exercise is closed when a set ends | It stays open and continues when the patient goes back to it | Otherwise those reps would need to be done again |
| – | The typical range and the guide keep the rest position they started with | The counter's own value drifts about 2° per rep, which would show in longer sets |

Not in this step: rejecting unsupported movements (6), layout and camera area (7), saving to the database (8).

## Tests

- All 16 clips: phases in order, empty overlay in every frame before the first complete rep, 4 reps each.
- `walk-in-01`: no state before sitting still shows a rep, and the total is 4, even with a recognizer that names the exercise from the first moment.
- Incomplete reps: not counted, overlay stays empty, tip shown, stored separately.
- Late start: hidden guide and hint, then a range that matches the normal one.
- Three planned exercises, one extra and one on the wrong side: right count and target for each.
- Plan: remaining sets only, either-side items, finished items, no plan.
- Snapshots of every state, looked at one by one.
- By hand on a device (open): Today → Start → camera without a step in between; a session to the first rep and to the rest screen.

## Done when

- [ ] Step 5 boxes in plan 03 §5 are ticked.
- [ ] Tested on the phone: the ready check's 1 s and 5° with a real person, seated, lying and standing.

`feat(live): show the guide after the first rep and use plan targets`
