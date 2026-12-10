# Stage 12 — Rule-based rep counter and measurement cue policy (MVP)

**Status:** Planned, not started.
**Depends on:** the [Stage 10](./STAGE_10_MEDIAPIPE_TRAINING.md) handoff bundle (`oof_traces/`, catalog, schema, `T`).
**Feeds:** [Stage 11](./STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md), which ports and freezes this policy, and the [Stage 13](./STAGE_13_DEMO_APP.md) app.
**Authorization required:** Yes (after STOP B in [master plan §9](./MASTER_PLAN.md)).
**Data:** the 16 train subjects only, through Stage 10 out-of-fold traces and their aligned OptiTrack traces.
**Modal budget slice:** ≤ $3 (CPU over cached traces).

---

## 1. Objective

Deliver MVP capabilities 3 and 4 as **deterministic rules over measurements**, with no learned form model and no human labels:

3. **Count reps** with a causal rule-based counter.
4. **Give cues from measurements**: range vs typical or vs a user-set goal, incomplete return, rep too fast, poor tracking, and wrong side or exercise. Torso lean and shoulder shrug are experimental tips.

The policy never says "correct", "good form", "perfect" or anything equivalent. It stays silent when the measurement cannot support a cue.

## 2. What can and cannot be checked

There are no human rep events or form labels. The check available is a **reference check**:

> Run the identical counter or cue rule on the OptiTrack angle trace of the same session (a reference instrument, never a model prediction) and compare its outputs with the same rule run on the MediaPipe-derived trace.

This shows that the phone measurement reproduces what the rule finds on the reference instrument. It does **not** show that the rule counts what a person would count, or that a cue is clinically appropriate. Errors in the rule itself are shared by both sides and are invisible to the check. Every output checked this way is labeled **"reference-checked, not human-verified"**.

The four-rep capture protocol is **not** a label. The distribution of reference counts per exercise is reported only as a plausibility diagnostic. If it looks implausible (for example, most sessions far from the protocol count), stop and report. Do not tune the rule toward four.

## 3. Rep counter

### 3.1 Signals

| Exercises | Counter signal | Reference signal | Notes |
| --- | --- | --- | --- |
| `01`–`09`, `13` | Selected target angle `q50` from the shipped pipeline (predicted route) | Same target from `p3d` | Primary path |
| `10`, `14` (horizontal openings) | Upper-arm azimuth about vertical up (elbow − shoulder, projected on the horizontal plane) | Same from `p3d` with the package vertical | Counts are invariant to a constant yaw offset between frames |
| `11`, `15` (external rotation) | Forearm azimuth about the upper-arm axis (wrist − elbow) | Same from `p3d` | Offset-invariant |
| `12`, `16` (pendulum) | Unwrapped wrist azimuth about vertical; one rep = one full 360° circle | Same from `p3d` | Offset-invariant |

Azimuth signals need the up direction, so they abstain whenever the tilt gate (`T`, Stage 10 §5.4) is exceeded. The rows for `10`–`12` and `14`–`16` are a secondary path: if their reference check fails, counting is disabled for those exercises. No range-of-motion cue ever uses these signals.

### 3.2 State machine (causal, per stream)

```text
IDLE ─(stable route + tracking OK)→ READY ─(excursion ≥ A_min from baseline)→ OUTBOUND
OUTBOUND ─(reversal with prominence ≥ h, dwell ≥ d_turn)→ RETURN
RETURN ─(back within r_ret of baseline, dwell ≥ d_end)→ COUNT (+1), refractory t_ref → READY
any ─(tracking gap > G, route change, tilt gate, reset)→ cancel cycle → IDLE
```

- **Smoothing:** causal one-euro (or EMA) filter. Never centered or future-looking.
- **Baseline:** robust running estimate of the rest value at the start of each cycle.
- **Holding through uncertainty:** short gaps ≤ `g` hold state. Longer gaps cancel the open cycle, which is never counted.
- **Not counted:** static holds, jitter below `A_min`, partial excursions that never reach the turn, or cycles cut by reset.
- **Per-rep record:** start, turn and end times, peak value with its `q05/q95`, start baseline, end value, duration and a completeness flag.
- **Parameters:** `A_min`, `h`, `r_ret`, `d_turn`, `d_end`, `t_ref`, `g`, `G` are set **per target kind** (knee, thigh, arm elevation, each azimuth type), not per exercise, to limit overfitting with 16 subjects.

### 3.3 Tuning protocol (train subjects only)

1. Use Stage 10's four subject-grouped folds.
2. For each fold, choose parameters on three folds and measure on the held-out fold. Aggregate over the 16 subjects.
3. Selection objective: completion-event F1 between the phone-trace counter and the reference-trace counter, then count MAE. Ties go to the more conservative setting (fewer counts).
4. Final parameters are chosen once on all 16 subjects and frozen in `configs/policy_mvp_v1.yaml`.
5. The **same parameters** run on both the reference trace and the phone trace. The reference side is never tuned separately to make agreement easier.

### 3.4 Metrics (reported per exercise and per camera; unsupported if < 3 subjects)

- **Count agreement:** per session and view, exact-count rate, count MAE and signed bias.
- **Events:** one-to-one matching of completion events within ±0.5 s, with precision, recall and F1. Also duplicated and missed counts, and completion latency (phone event time − reference event time).
- **Reference plausibility:** the reference count distribution per exercise (§2).

## 4. Cues

### 4.1 Cue list

Each cue has a trigger, a silence condition, a reference check and a status. Range-of-motion cues apply only to the exercises whose angle is shown (`01`–`09`, `13`).

| Cue | Trigger (per completed rep unless stated) | Silent when | Reference check | Status |
| --- | --- | --- | --- | --- |
| Poor tracking / reposition | Chain visibility < `v_min`, detection lost > 1 s, chain joints outside the image, or tilt > `T`; continuous, not per rep | — (highest priority) | On out-of-fold traces, frames flagged poor must have higher angle error than unflagged ones (risk–coverage) | Unvalidated |
| Wrong side / wrong exercise | User has set an assigned exercise **and** the stable predicted exercise or side differs for ≥ `t_mis` s. Side mismatch and movement mismatch get different messages. | No assignment set; route not stable; recognition abstains | Stage 11 simulated assignments against clip labels | Validated if the Stage 11 gate passes |
| Range vs user goal | Rep peak interval entirely short of the goal (`q95` short), or entirely at or past it (`q05` at or past) | Interval straddles the goal; no goal set | Same rule on the OptiTrack peak with a grid of synthetic goals | Unvalidated (reference-checked) |
| Range vs typical | No user goal set and rep peak interval entirely short of the reference band's lower edge (P10 of train-subject OptiTrack per-rep range) | Interval straddles; exercise diagnostic-only | Same rule on OptiTrack peaks | Unvalidated (reference-checked) |
| Incomplete return | End value interval entirely more than `r_inc` away from the start baseline before the next rep or a timeout | Interval straddles; tracking gap | Same rule on OptiTrack trace | Unvalidated (reference-checked) |
| Rep too fast | Rep duration < P5 of train-subject OptiTrack rep durations for that exercise | Rep boundaries uncertain (gap inside the rep) | Same rule on OptiTrack trace | Unvalidated (reference-checked) |
| Torso lean (tip) | Trunk vector (hip-mid → shoulder-mid, world) deviates > `θ_lean` from the user's own session-start baseline, sustained ≥ 1 s during a rep | Tilt gate; trunk landmarks low visibility | None possible (OptiTrack has limb joints only) | Experimental, off by default |
| Shoulder shrug (tip) | Shoulder-to-ear vertical distance (landmarks 7/8 vs 11/12) drops > `δ_shrug` vs session baseline during arm exercises | Same as above | None possible | Experimental, off by default |

### 4.2 Typical reference bands

"Typical" bands (range P10/P90 and duration P5 per exercise) are aggregate percentiles over train-subject OptiTrack reps segmented by the frozen counter. They describe the people recorded in this dataset, whose clinical status is not documented. They are not targets. Only aggregates are stored. The app's wording says "than typical in our reference recordings" and never "you should".

### 4.3 Priority, rate limiting and wording

- **Priority:** poor tracking > wrong side/exercise > range vs goal > incomplete return > range vs typical > too fast > experimental tips.
- **Rate limits:** at most one cue per completed rep. A cooldown of ≥ 10 s per cue type. Stale cues (rep older than 3 s) are dropped. Contradictory cues are suppressed.
- **Text:** all cue text lives in `configs/cue_text_v1.yaml` and must be measurement statements or neutral tips. Examples: "Reached 72° (±6°). Goal 90°." "Didn't return fully to the start position." "That rep was quicker than typical in our reference recordings."
- **Banned-words test:** a unit test fails on "correct", "incorrect", "good form", "bad form", "perfect", "wrong form", "you should" and similar phrasing.
- **Positive messages:** only factual ones: "Rep 3 counted", "Goal reached (≥ 90°)".

### 4.4 Cue reference-check metrics

For each cue, compare the cue fired on the phone trace with the cue fired on the OptiTrack trace, using the same rep segmentation from the reference counter. Report precision, recall, false cues per minute and per-rep agreement, per exercise and per camera. Silence is preferred, so precision is the primary metric.

## 5. Implementation

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/policy/rep_counter.py` | Create: causal state machine (§3) |
| `ml/rehablens_ml/policy/signals.py` | Create: angle and azimuth signals for MediaPipe and `p3d` inputs |
| `ml/rehablens_ml/policy/cues.py` | Create: cue rules, priority, cooldown (§4) |
| `ml/modal/policy_check.py` | Create: runs tuning and reference checks over `oof_traces/` (train only; guard rejects other splits) |
| `configs/policy_mvp_v1.yaml` | Create: frozen parameters and aggregate bands, plus catalog and handoff fingerprints |
| `configs/cue_text_v1.yaml` | Create: cue text |
| `tests/test_rep_counter.py` | Create: synthetic traces covering clean reps, holds, jitter, partials, gaps, resets, route change, pendulum wrap-around, offset invariance and no future access |
| `tests/test_cue_policy.py` | Create: straddling intervals stay silent, priority, cooldown, no assignment → no mismatch cue, banned words |

This Python implementation is the reference. Stage 11 ports it to Kotlin and requires identical outputs on shared fixtures.

## 6. Completion checklist

- [ ] Counter and cue code with the unit tests above passing.
- [ ] Out-of-fold reference-check results per exercise and per camera, worst cells listed, unsupported cells marked, and the reference-count plausibility table.
- [ ] `configs/policy_mvp_v1.yaml` and `configs/cue_text_v1.yaml` frozen; aggregates only.
- [ ] Redacted summary added to [MediaPipe results](../documentation/mediapipe_results_v1.md). Cost ledger ≤ $3.
- [ ] No calibration or test subject touched.

## 7. Execution log

_Empty. Filled after authorization._
