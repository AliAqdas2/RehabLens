# 03: Live session

**Status:** step 5 built, device test open; steps 6 and 7 not started · **Steps:** 5 (sequence and counting), 6 (recognition), 7 (screen) · **Depends on:** [01](01_AUDIT_AND_DESIGN_SYSTEM.md), [02](02_SCREENS_AND_NAVIGATION.md) §2, [04](04_LOCAL_DATA.md)

Required sequence:

**Live camera → exercise detection → supported exercise identified → exercise-specific counting → first rep completed → guided skeleton overlay → continued guided session**

---

## 1. Today's pipeline (keep)

```
CameraX 4:3 ─► CameraPoseSource ─► PoseEngine (MediaPipe Full, CPU, upright, unmirrored, up to ~30 fps)
                                        │ image landmarks (drawing) + world landmarks (models)
                                        ▼
                               LiveSessionEngine
        drawing: PoseSmoother ─► OverlayFrame ─► SessionOverlay (one canvas over the preview)
        models:  15 Hz samples ─► recognizer ─► StableDecider (≥0.6 for 15 steps)
                                        └─► ExerciseTracker: that exercise's own signal and counter
```

Counting is already exercise-specific: joint angle for 01–09 and 13, arm direction for 10/11/14/15, and wrist circles for 12/16, each with its own parameters from `policy_mvp_v1.json`. Steps 5–7 change the order of events, the targets and the screen. They **don't** change features, models, policy values or `RepCounter`/`CircleCounter`.

## 2. States after the change (step 5)

| Phase | Enters when | On screen | Counting | Skeleton and guide |
|---|---|---|---|---|
| **GET_READY** | session, set or resume begins | camera, "Get into your starting position" | off | hidden |
| **DETECTING** | body visible and settled | "Start your exercise" | off, samples kept for catch-up | hidden |
| **NOT_RECOGNIZED** | moving, but no supported exercise accepted (step 6) | "This movement isn't recognized" | off | hidden |
| **COUNTING** | supported exercise accepted | exercise name, side, count | on | hidden |
| **GUIDED** | first completed rep of this exercise | count, tips, range bar | on | **visible** |

`PAUSED`, `LOST_BODY`, `SET_COMPLETE` and `DONE` stay as they are. Losing the body in GUIDED dims the skeleton and returns to GUIDED.

```mermaid
stateDiagram-v2
  [*] --> GET_READY
  GET_READY --> DETECTING: visible and settled
  DETECTING --> COUNTING: supported exercise accepted
  DETECTING --> NOT_RECOGNIZED: moving, nothing accepted
  NOT_RECOGNIZED --> COUNTING: supported exercise accepted
  COUNTING --> GUIDED: first completed rep
  COUNTING --> COUNTING: another exercise accepted
  GUIDED --> COUNTING: another exercise, not yet unlocked
  GUIDED --> SET_COMPLETE: target reached
  SET_COMPLETE --> GET_READY: rest over
```

### 2.1 GET_READY replaces the fixed 3 s countdown (F1)

The patient taps Start at the phone, walks back and sits or lies down. So the app should wait for the person rather than for a clock:
- leave GET_READY when one of the supported working limbs is visible and the body has been still for about 1 s;
- if the person is visible for 10 s without being still, continue anyway. Counting works, and the range, guide and tips stay off as today, because the start position isn't known;
- catch-up history starts at that moment, so walking and sitting down can never be counted;
- give a short sound or vibration when ready, because the patient is 2 m away.

"Still" reuses the idea in `ExerciseTracker.checkStart()`. It is measured on the world landmarks of the trunk and limbs, since the exercise isn't known yet. Start values are 1 s and 5°. Tune them on the phone and record the result here.

### 2.2 When the overlay unlocks

- It unlocks on the first event with `completeReturn == true` for the current exercise: out **and** back. A full circle counts for the pendulum.
- If that rep was found during catch-up, the overlay unlocks the moment the exercise is named. The order of the sequence still holds.
- It is remembered per exercise ID for the session: later sets of the same exercise show it again after GET_READY, and a different exercise has to earn it.
- Before unlocking, `OverlayFrame.pose` and `OverlayFrame.guide` are both null, so the screen *cannot* draw them. The gate is in the engine and not in the UI.

### 2.3 What the overlay shows

- **You:** the patient's tracked skeleton in teal, from the current pose.
- **Guide:** the patient's own body in translucent white, with the working limb where a typical rep ends (`GuideBuilder`), or the wrist's circle for the pendulum. It comes from the detected exercise and this patient's start position, so it isn't an animation.
- **Joint to fix:** amber, only while a tip is shown.

If the start position wasn't captured, only the skeleton unlocks, and the panel says "Hold still in your starting position to see the guide". The tracker learns the position later: 3 s of stillness sets its rest value and the next movement sets the direction ([why 3 s](steps/STEP_05_LIVE_SEQUENCE.md)). Keep this in `ExerciseTracker`. Don't touch `RepCounter`.

### 2.4 Counting rules

| Requirement | How |
|---|---|
| No duplicates | Existing refractory time, plus `lastT` and last-event checks when switching exercises |
| No incomplete movements | Events with `completeReturn == false` don't raise the count (F4). They trigger the tip and are stored as `incompleteReps` |
| No false counts | GET_READY, the recognition gates (§3), the tilt gate and limb visibility |
| Right logic per exercise | `ExerciseTracker` is created from the detected exercise's policy entry |

The Python reference and golden tests include incomplete events, so the filter belongs in `LiveSessionEngine`, not in the counter.

### 2.5 Targets per exercise

`SessionPlan(repsPerSet, sets, restSec)` becomes a list of planned items with exercise, sets left, reps and rest. An item may accept either side, as the starter plan's items do.

- The **recognizer** decides which exercise is being done. The plan only supplies its target. It never overrides the model.
- A planned exercise shows "3 of 12 reps" and "Set 2 of 3".
- A supported exercise that isn't planned shows "Not in today's plan", and one whose sets are done shows "Planned sets done". Both count upward without a target, and are saved as extras.
- If an item is for one side only, the other side is a different exercise. Show the existing cue text "This looks like the other side. Your plan says …".
- If the exercise switches mid-set, each keeps its own count, as now.
- The session is complete when all planned sets are done. Without a plan it runs until End session.
- The rest screen names the next planned exercise.

## 3. Only supported exercises (step 6)

**The limit:** the model was trained on 16 classes and has no "none of these" class. It always names one, sometimes with high confidence, even for an empty picture. High probability alone can't prove that a movement is supported. No threshold can be derived from the current data either, because the dataset has no other movements.

Add a `RecognitionGate` in `core/…/live/` between the model and `switchTo()`. All checks must pass:

| # | Check | Status |
|---|---|---|
| G1 | A body is found in ≥80% of the last 2 s, and the limb is visible | exists |
| G2 | Top class ≥0.6 for 15 steps | exists, from the policy |
| G3 | The model's own **side** and **posture** outputs agree with the catalog entry of the top class | new; the outputs are already computed |
| G4 | The measured posture agrees: trunk near horizontal for supine, near upright otherwise; thigh near horizontal for seated. Only with a level phone, with wide margins | new |
| G5 | The named exercise's own signal moves by at least its counter's minimum, while recognition holds | new |

`SessionModels.recognize` must then return side and posture as well as class probabilities. `ScriptedModels` and the tests follow.

**Messages**

| Situation | Text |
|---|---|
| Moving for 8 s, nothing accepted | "This movement isn't recognized. RehabLens follows 8 exercises." with "See exercises" |
| Accepted, then confidence drops briefly | keep the exercise (as today) |
| Accepted, then a clearly different movement: G3 or G4 fails for 3 s | stop counting and go back to detecting; keep the count |
| Standing or lying still | "Start your exercise". Not called unsupported |

Nothing exercise-specific (name, count, range, tip, guide) appears until the gate accepts.

**How we check it.** Tune on the phone, log only numbers in debug builds, and follow the protocol in plan 05 §4:
- supported: all 16 IDs;
- unsupported: standing still, walking, squat, arm curl, jumping jacks, waving, sitting down and standing up, reaching for the phone.

**If unsupported movements still get counted,** the proper fix is to retrain the recognizer with an "other" class. That needs new negative recordings, a Modal run and a new bundle, so it is a separate decision. Don't hide the problem behind stricter thresholds that also reject real exercises.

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
- Before an exercise is named: no "0 of 4 reps" and no legend. Title "Finding your exercise".
- Between naming and the first rep: "Complete one full rep to turn on the guide".
- A small status, "We can see you" or "Step into the picture", replaces the skeleton as feedback until the overlay unlocks.
- The "Experimental" label leaves the live screen. It moves to the summary and About (plan 02).
- The patient stands 2 m away, so the count and the tip come first. Text over the camera keeps its shadow, and contrast is checked on a bright picture.
- Permission, notice, pause, settings, end dialog and errors use the new components.
- Debug builds: a tap on the title toggles fps, pose time, top probability, gate result and q05–q95.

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
- [x] A session with three planned exercises, one extra and one single-side item done on the wrong side ends with the right count and target for each.

**Step 6**
- [ ] Unit tests for every gate, with the 16 clips all accepted.
- [ ] Device results are written into plan 05's table, including failures.
- [ ] The app never shows a name that isn't in the catalog.

**Step 7**
- [ ] Snapshots of every state at 390×844, 360×640 and 412×915.
- [ ] On the phone: the skeleton lies on the body with the front and rear cameras, standing, seated and lying.
- [ ] Head and feet of a person lying 2 m away are visible.
- [ ] Sync and frame-rate targets are met over 10 minutes, or the measured values and the decision are recorded.
