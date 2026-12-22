# Experiment: LG 180 Hz quick probe no relimiting

## Status
- `done`
- Start time: 2026-06-24 11:17 UTC

## Purpose
Remove redundant re-limiting from the quick probe helper.

## Hypothesis
If quick probe construction trusts the already limited quick-screen sets, setup gets cheaper without changing the shortlist.

## Control
The previous quick probe helper, which re-applied `limit_scenarios` to already limited sets.

## Variable
Make the quick probe helper concatenate the limited scenario sets directly.

## Primary Metric
Quick-mode setup cost and regression coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick probe construction
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick probe no longer re-limits already limited scenario sets.
- The focused test suite passed.

## Conclusion
- The quick loop is a little tighter again.

