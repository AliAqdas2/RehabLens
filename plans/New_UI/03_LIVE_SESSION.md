# 03: Live session

**Status:** steps 5 and 6 built, device test open; step 7 not started · **Steps:** 5 (sequence and counting), 6 (selected exercise), 7 (screen) · **Depends on:** [01](01_AUDIT_AND_DESIGN_SYSTEM.md), [02](02_SCREENS_AND_NAVIGATION.md) §2, [04](04_LOCAL_DATA.md)

Required sequence:

**Exercise selected → live camera → exercise-specific counting → first rep completed → guided skeleton overlay → continued guided session**

---

## 1. Today's pipeline (keep)

```
CameraX 4:3 ─► CameraPoseSource ─► PoseEngine (MediaPipe Full, CPU, upright, unmirrored, up to ~30 fps)
                                        │ image landmarks (drawing) + world landmarks (models)
                                        ▼
                               LiveSessionEngine
        drawing: PoseSmoother ─► OverlayFrame ─► SessionOverlay (one canvas over the preview)
        models:  15 Hz samples ─► recognizer ─► MovementCheck: clearly different from the selection?
                                        └─► ExerciseTracker: the selected exercise's own signal and counter
```

Counting is already exercise-specific: joint angle for 01–09 and 13, arm direction for 10/11/14/15, and wrist circles for 12/16, each with its own parameters from `policy_mvp_v1.json`. Steps 5–7 change the order of events, the targets and the screen. They **don't** change features, models, policy values or `RepCounter`/`CircleCounter`. Since step 6 the live session counts angle and direction exercises with its own `SelectedRepCounter`.

## 2. States after the change (steps 5 and 6)

| Phase | Enters when | On screen | Counting | Skeleton and guide |
|---|---|---|---|---|
| **GET_READY** | session, set or resume begins | camera, "Get into your starting position" | off | hidden |
| **COUNTING** | body visible and settled | exercise name, side, count | on | hidden |
| **GUIDED** | first completed rep of this exercise | count, tips, range bar | on | **visible** |

`PAUSED`, `LOST_BODY`, `SET_COMPLETE` and `DONE` stay as they are. Losing the body in GUIDED dims the skeleton and returns to GUIDED.

```mermaid
stateDiagram-v2
  [*] --> GET_READY
  GET_READY --> COUNTING: visible and settled
  COUNTING --> GUIDED: first completed rep
  GUIDED --> SET_COMPLETE: target reached
  SET_COMPLETE --> GET_READY: rest over
```

### 2.1 GET_READY replaces the fixed 3 s countdown (F1)

The patient taps Start at the phone, walks back and sits or lies down. So the app should wait for the person rather than for a clock:
- leave GET_READY when the selected exercise's limb is visible and the body has been still for about 1 s;
- if the person is visible for 8 s without being still, continue anyway. Counting works, and the range, guide and tips stay off as today, because the start position isn't known;
- counting starts at that moment, so walking and sitting down can never be counted;
- give a short sound or vibration when ready, because the patient is 2 m away.

"Still" reuses the idea in `ExerciseTracker.checkStart()`. It is measured on the world landmarks of the trunk and the selected limb. Start values are 1 s and 5°. Tune them on the phone and record the result here.

### 2.2 When the overlay unlocks

- It unlocks on the first event with `completeReturn == true` for the current exercise: out **and** back. A full circle counts for the pendulum.
- It is remembered per exercise ID for the session: later sets of the same exercise show it again after GET_READY, and a different exercise has to earn it.
- Before unlocking, `OverlayFrame.pose` and `OverlayFrame.guide` are both null, so the screen *cannot* draw them. The gate is in the engine and not in the UI.

### 2.3 What the overlay shows

- **You:** the patient's tracked skeleton in teal, from the current pose.
- **Guide:** the patient's own body in translucent white, with the working limb where a typical rep ends (`GuideBuilder`), or the wrist's circle for the pendulum. It comes from the selected exercise and this patient's start position, so it isn't an animation.
- **Joint to fix:** amber, only while a tip is shown.

If the start position wasn't captured, only the skeleton unlocks, and the panel says "Hold still in your starting position to see the guide". The tracker learns the position later: 3 s of stillness sets its rest value and the next movement sets the direction ([why 3 s](steps/STEP_05_LIVE_SEQUENCE.md)). Keep this in `ExerciseTracker`. Don't touch `RepCounter`.

### 2.4 Counting rules

| Requirement | How |
|---|---|
| No duplicates | Existing refractory time, plus `lastT` and last-event checks when switching exercises |
| No incomplete movements | Events with `completeReturn == false` don't raise the count (F4). They trigger the tip and are stored as `incompleteReps` |
| No false counts | GET_READY, the check for a different movement (§3), the tilt gate and limb visibility |
| Right logic per exercise | `ExerciseTracker` is created from the selected exercise's policy entry |

The Python reference and golden tests include incomplete events, so the filter belongs in `LiveSessionEngine`, not in the counter.

### 2.5 Targets per exercise

`SessionPlan(repsPerSet, sets, restSec)` becomes a list of planned items with exercise, sets left, reps and rest. An item may accept either side, as the starter plan's items do.

- The **selection** decides which exercise is counted. The model never changes it (step 6, §3).
- A planned exercise shows "3 of 12 reps" and "Set 2 of 3". After its last set the next planned exercise follows.
- An exercise the patient picked without open sets today counts upward without a target until End session.
- If an item is for one side only, the other side isn't counted: "This looks like the other side."
- The session is complete when all planned sets are done. Without a plan it runs until End session.
- The rest screen names the next planned exercise.

## 3. Only the selected exercise (step 6)

The patient selects the exercise, by following the plan in order or by picking one. Only that exercise is counted, from the first rep on. This replaced the recognition gate planned here before, after the phone test of step 5 ([details and limits](steps/STEP_06_SELECTED_EXERCISE.md)).

**The limit:** the model was trained on 16 classes and has no "none of these" class. It always names one, sometimes with high confidence. So it doesn't choose the exercise. It only stops the count when it is clearly sure of a different one.

| Situation | What happens |
|---|---|
| Selected exercise, or one with the same posture and angle | counts |
| Another exercise ≥0.8 and the selected one <0.2, for 3 s | "This looks like …", counting on hold, with "Count anyway" |
| The disagreement is gone for 1 s | counting goes on |
| The model disagrees only briefly | reps are held, then added |
| Standing or lying still | nothing counts |

**Not covered:** a movement outside the 8 exercises that moves the selected joint like a rep does can be counted. Test this with the protocol in plan 05 §4C: standing still, walking, squat, arm curl, jumping jacks, waving, sitting down and standing up, reaching for the phone. The proper fix is to retrain the model with an "other" class, which needs new recordings and is a separate decision.

## 4. The screen (step 7)

In the reference, the grey area (`#2B3437`, labelled "Live camera feed") fills the screen behind the controls. That is the real camera.

**Camera area (fixes U6).** Place the preview from the top of the screen down to the top of the bottom panel, not behind the opaque panel. It looks the same as the reference, and more of the patient is visible:

| S23+, 384×832 dp, 4:3 camera | Visible camera width |
|---|---|
| Full screen behind the panel (now) | about 62%, lower part covered by the panel |
| Above a 240 dp panel | about 86%, nothing covered |

- The panel keeps **one fixed height** in every live state, so the preview never jumps or rescales.
- `SessionOverlay` uses exactly the same bounds as `PreviewView`, and `uprightToView` keeps doing the crop. Add a `FrameMappingTest` case for the new size.
- If the working limb is in the picture but outside the visible crop, say "Move to the middle of the picture". The model sees it, but the patient can't.

**Layout, from the reference**

| Place | Content |
|---|---|
| Top bar | close · exercise name and "Left · Set 2 of 3" · pause |
| Top left | rep count at 80 sp, "of 12 reps" |
| Top right | legend "You" / "Guide", only in GUIDED |
| Panel line 1 | one instruction or tip, 18 sp semibold, at most two lines |
| Panel line 2 | detail, for example "Moved 39°. Typical: 49–81°." |
| Panel bar | angle with the typical zone ; only for exercises with a shown angle |
| Panel bottom | End session |

**Changes from the current screen**
- Before the first rep: no legend, and "Complete one full rep to turn on the guide".
- A small status, "We can see you" or "Step into the picture", replaces the skeleton as feedback until the overlay unlocks.
- The "Experimental" label leaves the live screen. It moves to the summary and About (plan 02).
- The patient stands 2 m away, so the count and the tip come first. Text over the camera keeps its shadow, and contrast is checked on a bright picture.
- Permission, notice, pause, settings, end dialog and errors use the new components.
- Debug builds: a tap on the title toggles fps, pose time, top probability, movement check and q05–q95.

**Keeping the skeleton in sync.** The preview shows the newest camera frame, while the skeleton belongs to the frame MediaPipe just finished, so it trails by the processing time.
- Measure it: log frame timestamp to draw time in debug builds. Target: median ≤100 ms, p95 ≤150 ms.
- If it is too slow, in this order: keep the analysis image at the smallest 4:3 size that doesn't hurt parity; avoid bitmap copies in `toUprightBitmap`; test the GPU delegate, but only after the CPU/GPU comparison in `mobile/TESTING.md` §4.
- Don't predict positions ahead. That draws a pose nobody measured.

## 5. Accepted when

**Step 5**
- [x] For all 16 exercises, the replay tests show the phases in the required order, and `pose` and `guide` are null in every frame before the first completed rep.
- [x] 4 reps are still counted for each of the 16 clips. No rep comes from walking or sitting down (new synthetic clip: walk in, sit, then exercise).
- [x] An incomplete rep neither counts nor unlocks the overlay.
- [ ] Start from Today opens the camera directly, with today's remaining planned sets.
- [x] A session with three planned exercises ends with the right count and target for each.

**Step 6**
- [x] Unit tests: the 16 clips count 4 reps when selected, and a clearly different movement isn't counted.
- [ ] Device results are written into plan 05's table, including failures.
- [x] The app never shows a name that isn't in the catalog.

**Step 7**
- [ ] Snapshots of every state at 390×844, 360×640 and 412×915.
- [ ] On the phone: the skeleton lies on the body with the front and rear cameras, standing, seated and lying.
- [ ] Head and feet of a person lying 2 m away are visible.
- [ ] Sync and frame-rate targets are met over 10 minutes, or the measured values and the decision are recorded.
