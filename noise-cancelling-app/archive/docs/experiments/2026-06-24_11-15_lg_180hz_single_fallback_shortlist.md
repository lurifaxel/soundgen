# Experiment: LG 180 Hz single fallback shortlist

## Status
- `done`
- Start time: 2026-06-24 11:15 UTC

## Purpose
Stop quick mode from fully evaluating multiple fallback candidates when no screened candidate passes the quick gate.

## Hypothesis
If quick mode only promotes one fallback candidate in the no-pass case, it will spend less time on weak candidates without changing the main pass-first path.

## Control
The previous quick mode, which fully evaluated the top screened fallback set even when nothing passed the quick gate.

## Variable
Use a single fallback candidate when the quick gate produces no passers.

## Primary Metric
Quick-mode full-evaluation count and regression coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick screening fallback behavior
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick mode now promotes just one fallback candidate when nothing passes the quick gate.
- The focused test suite passed.

## Conclusion
- The quick loop is tighter again.

