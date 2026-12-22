# Experiment: LG 180 Hz quick baseline deferral

## Status
- `done`
- Start time: 2026-06-24 11:08 UTC

## Purpose
Reduce quick offline loop cost by deferring full baseline evaluation until after shortlist selection.

## Hypothesis
If quick mode skips baseline-suite work until after the shortlist is known, the same candidate search will finish faster without changing candidate ranking.

## Control
The previous quick mode, which evaluated the full baseline suite before screening any candidate.

## Variable
Move baseline-suite evaluation to the post-shortlist path in quick mode.

## Primary Metric
Quick-mode runtime and test coverage for `tests/optimize_sim.py`.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick mode, screening limit, top-k shortlist
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick mode now defers full baseline evaluation until after shortlist selection.
- The focused test suite passed.

## Conclusion
- The offline loop is cheaper now.

