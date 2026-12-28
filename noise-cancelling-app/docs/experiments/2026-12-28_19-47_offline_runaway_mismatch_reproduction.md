# Experiment: offline runaway mismatch reproduction

## Status
- `done`
- Start time: 2026-12-28 19:47 UTC

## Purpose
Test whether the primary-only phone growth can be reproduced by a saved speaker
path mismatch after the accepted startup probe.

## Control
Use the existing made-up Mac with a steady 120 Hz source and the saved path.
Force the startup probe doubt to the observed `0.283` while keeping the existing
acceptance gates and controller guard.

## Variable
Scale the true speaker path to `0.56`, `0.8`, `1.0`, `1.2`, and `1.5` times the
saved path. Add a plausible 48-sample delay shift in the earlier matrix.

## Primary Metric
Late estimated hum level, modeled listening-point change, and guard stop time.

## Setup
- Offline made-up Mac only. No hardware or audio devices.
- Source: steady 120 Hz, peak `0.0028`.
- Saved startup heard ratio target: `0.560`.
- Forced startup doubt: `0.283`.
- Existing `scripts/simulate_glide_full_test.py` and `scripts/simulate_glide_guard.py`
  models supplied the path and controller structure.
- Commit at planning: b6d9b8d.

## Run Command
Inline Python with `OPENBLAS_NUM_THREADS=1`, using
`rehearse_live.made_up`, `Live._probed`, and the existing simulator path model.

## Results
All fixed-mismatch cases ran through 48 simulated seconds without a guard stop.
The saved probe accepted ratios `0.56`, `0.8`, `1.0`, `1.2`, and `1.5`.
The late estimated hum levels were stable near `0.0023..0.0038`.

## Decision
`discard` this mismatch-only explanation.

## Conclusion
The recorded phone growth and controller estimate increase were not reproduced
by these sampled fixed path gains, phase shifts, steady source, and startup
doubt. This does not rule out every fixed mismatch outside the sampled range.
The real run needs a time-varying source or path, a command update failure, or
another physical effect not present in this model.

## Next Step
Do not tune the growth gate from this run. Compare controller and phone timestamps
against a dynamic path or source trace if those recordings become available.
