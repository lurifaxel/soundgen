# Experiment: LG 180 Hz quick simulation cache

## Status
- `done`
- Start time: 2026-06-24 11:10 UTC

## Purpose
Reuse identical config and scenario simulations across quick screening and shortlist evaluation.

## Hypothesis
If repeated scenario evaluations hit a shared cache, quick offline iteration will be cheaper without changing candidate selection.

## Control
The previous quick mode, which re-ran identical simulations for train slices and shortlist candidates.

## Variable
Add a shared simulation cache to `tests/optimize_sim.py`.

## Primary Metric
Quick-mode efficiency and regression coverage.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick mode, shortlist evaluation, cached simulation reuse
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_profiles.py tests/test_anc_simulation.py`

## Results
- Quick mode now reuses identical simulation results across repeated evaluations.
- The focused test suite passed.

## Conclusion
- The offline loop is cheaper again.

