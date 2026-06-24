# Experiment: LG 180 Hz quick screen, 96-tap winner

## Status
- `done`
- Start time: 2026-06-24 11:38 UTC

## Purpose
Record the latest quick offline screen after the 128-tap hardware failure.

## Hypothesis
If the current quick search rules are rerun against the updated candidate grid, the best screen will identify the next hardware-worthy narrowband profile.

## Control
The prior quick-screen winner with `filter_len=128`, `step_size=0.01688`, `leak=1e-6`, and `output_limit=1.0`.

## Variable
Rerun the quick search and inspect the new best candidate.

## Primary Metric
Offline screening gate plus candidate saturation.

## Stop Condition
Stop after one quick screen.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick shortlist and saturation cap
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode quick`

## Results
- The best candidate was `filter_len=96`, `step_size=0.03`, `leak=1e-6`, and `output_limit=0.7`.
- The quick screen passed the screening gate, but the winner was too hot for hardware promotion.

## Conclusion
- The next hardware attempt should not use this 96-tap candidate as-is.
