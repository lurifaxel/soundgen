# Experiment: LG 180 Hz pass-first quick shortlist

## Status
- `done`
- Start time: 2026-06-24 11:14 UTC

## Purpose
Avoid fully evaluating quick-screened candidates that already failed the quick gate when passing candidates exist.

## Hypothesis
If quick mode only promotes passing candidates into the full evaluation path, it will spend less time on weak candidates without changing the best passing result.

## Control
The previous quick mode, which fully evaluated the top screened candidates even when some candidates had already passed the quick gate.

## Variable
Make the quick shortlist pass-first, with a fallback to the top screened candidate if nothing passes.

## Primary Metric
Quick-mode full-evaluation count and regression coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick screening, shortlist selection, pass-first filter
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick shortlist now prefers passing candidates before any fallback candidate.
- The focused test suite passed.

## Conclusion
- The quick loop is cheaper and better aligned with the hardware promotion rule.

