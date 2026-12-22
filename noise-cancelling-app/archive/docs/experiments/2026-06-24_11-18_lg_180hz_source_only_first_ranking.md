# Experiment: LG 180 Hz source-only-first ranking

## Status
- `done`
- Start time: 2026-06-24 11:18 UTC

## Purpose
Bias the final candidate ranking toward source-only improvement instead of generic robustness alone.

## Hypothesis
If the final ranking uses no-cancellation delta before robustness, the selected offline winner will better match the absolute quieting target.

## Control
The previous final ranking, which prioritized generic robustness and saturation before source-only delta.

## Variable
Add no-cancellation source-only delta to the full-candidate sort order.

## Primary Metric
Ordering of full-evaluated candidates and regression coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: full-candidate ranking, no-cancellation delta
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Full-candidate ranking now considers source-only delta before generic robustness.
- The focused test suite passed.

## Conclusion
- The offline selector is more aligned with the absolute quieting goal.

