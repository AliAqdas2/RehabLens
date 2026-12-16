# Step 6: Count only the selected exercise

**Author:** Shahmeer · **Plan:** [03 §2.5 and §3](../03_LIVE_SESSION.md) · **Needs:** step 5
**Goal:** the exercise the patient selected is the only one counted, and fewer of its reps are missed.

This replaces the recognition gate that was planned as step 6. In the phone test of step 5, reps were missed and the wrong exercise was named. Likely causes, from the code: nothing counted until the model had named the exercise, the model could switch exercise, and the counter was strict about small reps and reps that don't come all the way back.

Features, models, policy values, `RepCounter` and `CircleCounter` don't change.

## Tasks

1. **Selection** (`core/…/live/LiveSessionEngine.kt`, `Model.kt`): the session always has one selected exercise, from the plan in order or picked by the patient. It counts as soon as the patient is ready. `DETECTING` and extras are gone.
2. **Side:** if none is selected, both limbs are followed and the one that completes a rep is shown. Limbs moving together count once.
3. **`MovementCheck.kt`:** the model only says when the movement is clearly different: another exercise at 0.8 or more and the selected one under 0.2, for 3 s. Counting then stops and the screen says what it looks like. It resumes after 1 s without that, or with "Count anyway". A rep finished during the doubt is held, then added or dropped.
4. **`SelectedRepCounter.kt`:** a more tolerant counter for an exercise that is already known.
5. **`ReadyCheck.kt`:** only the trunk and the selected limb must be still.
6. **App:** "Start this exercise" on the exercise page, "Choose an exercise" on Today without a plan or on a rest day, "Skip this exercise" in the pause panel, and a line of numbers in debug builds.

**Limits (starting values, to be tuned on the phone)**

| Setting | Step 5 | Step 6 |
|---|---|---|
| Movement needed for a rep | policy minimum, about 45% of typical | 60% of that, at least 12° |
| Return needed to finish | within 35% of the start | within 50% |
| Shortest rep | policy value | 0.6 s |
| Get ready gives up waiting after | 10 s | 8 s |

Tips still use the policy's own limits, so a small rep counts and can still get "Smaller range than typical".

**Decided while building**

| Planned | Done instead | Why |
|---|---|---|
| Pass looser values to `RepCounter` | An own counter, `SelectedRepCounter` | With looser values `RepCounter` counts slow reps twice: halfway back is still far enough out to start a new rep |
| Get ready gives up after 5 s | 8 s | 5 s was too short to walk in and sit down, so the walk was counted from |

Two exercises with the same posture and the same measured angle, such as the knee bends with and without support, are the same movement for the check. The app can't tell the patient that they picked the wrong one of the two.

## Tests

- All 16 clips, selected by name: 4 reps each, with the side found.
- A look-alike or the other side named all the time: still 4 reps, and the name never changes.
- A short wrong guess costs no rep. A clearly different movement isn't counted, and "Count anyway" works.
- Small reps and half returns count. Standing still, noise and walking in don't.
- Both limbs together count once. A plan for one side ignores the other.
- Plan: a picked exercise uses its open sets or has no target; a finished plan starts again.
- Snapshots of every changed state, looked at one by one.

## Done when

- [ ] On the phone: 4 slow reps of each of the 8 exercises are counted as 4, and a wrong exercise on purpose isn't counted.

**Not proven yet:** the limits come from the code and synthetic clips, not from people. A rep can still count before the model is sure that the movement is different. The dataset's 1,280 clips could measure the limits in a separate run.

`feat(live): count only the selected exercise`
