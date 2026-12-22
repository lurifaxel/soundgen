# Experiment: LG 180 Hz quick probe slice trim

## Status
- `done`
- Start time: 2026-06-24 11:13 UTC

## Purpose
Stop quick mode from building a limited validation slice that it never uses.

## Hypothesis
If quick probe slices are limited only for the train, phone-validation, and no-signal sets, quick setup gets cheaper without changing the shortlist.

## Control
The previous quick setup, which also limited the validation set even though quick probing never used it.

## Variable
Limit only the scenario sets consumed by quick probing.

## Primary Metric
Quick-mode setup cost and regression coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick probe slice construction
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick probe now limits only the scenario slices it uses.
- The focused test suite passed.

## Conclusion
- The quick loop is a little cheaper again.

