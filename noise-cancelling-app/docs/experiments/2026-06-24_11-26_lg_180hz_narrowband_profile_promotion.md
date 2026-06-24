# Experiment: LG 180 Hz narrowband profile promotion

## Status
- `done`
- Start time: 2026-06-24 11:26 UTC

## Purpose
Promote the new quick-search narrowband winner into the live controller profile.

## Hypothesis
If the live narrowband profile uses the 112-tap low-saturation winner, the hardware benchmark will improve relative to the old 48-tap profile.

## Control
The previous live narrowband profile with `filter_len=48`, `step_size=0.02812`, `leak=1e-5`, and `output_limit=1.0`.

## Variable
Update the live narrowband profile to the 112-tap low-saturation winner.

## Primary Metric
Profile contract coverage and focused unit tests.

## Stop Condition
Stop after one code change and one focused test run.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `src/anc_profiles.py`
- Important parameters: narrowband profile settings
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python -m pytest tests/test_anc_profiles.py tests/test_optimize_sim.py`

## Results
- The live narrowband profile now uses `filter_len=112`, `step_size=0.0225`, `leak=1e-6`, and `output_limit=0.9`.
- The focused test suite passed.

## Conclusion
- The live profile now matches the latest offline winner.

