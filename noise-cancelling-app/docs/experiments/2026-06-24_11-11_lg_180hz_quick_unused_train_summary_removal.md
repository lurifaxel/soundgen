# Experiment: LG 180 Hz quick unused train summary removal

## Status
- `done`
- Start time: 2026-06-24 11:11 UTC

## Purpose
Remove quick-mode work that was computed but never used.

## Hypothesis
If quick mode stops computing an unused training summary, screening gets cheaper without changing candidate selection.

## Control
The previous quick mode, which computed a train summary and then ignored it.

## Variable
Delete the unused `train_summary` evaluation from quick screening.

## Primary Metric
Quick-mode overhead and test coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick mode screening path
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick mode no longer computes an unused train summary.
- The focused test suite passed.

## Conclusion
- The offline loop is cheaper still.

