# Experiment: raw Mac guard for a glide swing

## Status
- `done`. Start time: 2026-12-28 13:29:42 UTC.

## Purpose
Measure whether a raw Mac microphone guard can see a louder modeled listening point.

## Hypothesis
A raw microphone rise may catch some swings, but spatial differences can hide a rise at the listening point.

## Control
Use the existing glide replay, saved setting, and 0.94 s speaker delay.

## Variable
Compare steady, nominal drift, and nominal drift with a 90 degree swing every 10 s.

## Primary Metric
Compare the first raw guard trigger with listening-point increases above 0 dB.

## Setup
- Simulation only. No audio devices or hardware.
- The guard uses the existing 1.6x threshold and three updates.
- The raw microphone baseline is measured in the first three seconds.
- The listening point uses the same proxy as the glide replay.
- Commit: e0da179ce386630d3949ab07915febfec1d18f13.

## Setup Command
None.

## Run Command
From `noise-cancelling-app/`:

```bash
OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_glide_guard
```

## Stop Condition
Stop on a controller stop or unexpected replay failure.

## Artifacts
- `scripts/simulate_glide_guard.py` observes the existing simulation without changing playback.

## Results
- Steady: raw guard first fired at 12.8 s. Worst modeled listening residual after 14 s was -15.9 dB.
- Nominal glide: no raw trigger. Worst modeled residual was -8.2 dB.
- Swing: first worse listening window at 14.7 s. Raw guard first fired at 15.7 s.
- Swing reached +5.5 dB at the modeled listening point. Several later windows were also worse.
- The existing controller stopped in none of the cases.

## Decision
`discard` the raw Mac threshold as a standalone listening-point guard.

## Conclusion
The raw threshold fired on the steady control despite a quiet modeled listening point after 14 s.
It also fired after the first worse swing window. The raw Mac and listening paths differ in this model.
The diagnostic never changed playback, so it cannot establish the effect of an actual stop.

## Next Step
Measure matched off/on levels at a fixed phone position. Check microphone processing before interpreting the result.

## End time
2026-12-28 13:37:28 UTC.
