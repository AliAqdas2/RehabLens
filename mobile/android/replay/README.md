# Replay recordings for the live session screen

Used by debug builds and tests only. A release build does not contain them.

All recordings are **synthetic**: a small body model moves in front of a virtual camera. No person was
filmed. They test the app's logic and say nothing about accuracy on people.

- `exercise-01.json` to `exercise-16.json`: four typical reps of each exercise in `catalog_v1.json`.
- `small-range-01.json`, `too-fast-09.json`, `out-of-frame-01.json`: cases that should trigger a cue or
  the lost-tracking state.
- `walk-in-01.json`: walks in, sits down, rests, then does four reps. Those four must count. Counting from
  the first frame gets it wrong: the reference finds only one, because walking spoils the start position.

In a replay the exercise name is **scripted**, because the trained recognizer was not trained on
synthetic bodies. The release app always uses the trained models.

Regenerate from the repo root (this also counts every clip with the bundle's Python reference):

```bash
ml/.venv/bin/python -I ml/scripts/make_live_session_replays.py
```
