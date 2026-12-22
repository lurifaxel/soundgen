# Experiment: LG 180 Hz narrowband profile promotion, 112-tap winner

## Status
- `done`
- Start time: 2026-06-24 12:01 UTC

## Purpose
Promote the latest full-search narrowband winner into the live controller profile.

## Hypothesis
If the live narrowband profile uses the 112-tap lower-output winner, the one-round hardware smoke will improve versus the previous 48-tap profile.

## Control
The previous live narrowband profile with `filter_len=48`, `step_size=0.02812`, `leak=1e-5`, and `output_limit=1.0`.

## Variable
Update the live narrowband profile to the 112-tap lower-output winner.

## Primary Metric
Focused unit tests plus one-round hardware smoke versus canonical.

## Stop Condition
Stop after one code change, one focused test run, and one bounded benchmark.

## Setup
- Device(s): LG H870 source, JBL Flip 5 source output, MacBook Pro Speakers anti output
- Signal type: LG `default` source profile
- Control path: `src/anc_profiles.py`
- Important parameters: narrowband profile settings
- Source settings: live source playback required
- Anti-noise settings: live anti-noise playback required
- Hardware check: required after the code change

## Run Command
`./.venv/bin/python -m pytest tests/test_anc_profiles.py tests/test_optimize_sim.py`

## Results
- Focused tests passed.
- One-round hardware smoke failed versus canonical.
- The candidate was worse than canonical on mean final-hold reduction.

## Conclusion
- The 112-tap lower-output winner did not survive hardware.
