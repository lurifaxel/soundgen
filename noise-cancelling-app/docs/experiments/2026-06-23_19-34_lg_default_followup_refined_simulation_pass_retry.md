# Experiment: LG default follow-up refined simulation pass retry

## Status
- `failed`
- Start time: 2026-06-23 19:34 UTC
- End time:   2026-06-23 19:39 UTC

## Purpose
Check whether a fresh full simulation pass can tighten the current best LG `default` candidate.

## Hypothesis
If we rerun the full offline optimizer around the current best profile, the best candidate will improve absolute source-only quieting and stay durable enough for hardware validation.

## Control
The current refined narrowband profile and the previous full simulation winner.

## Variable
Run the optimizer in full mode again using the persisted best config.

## Primary Metric
Best candidate `passed_thresholds` status, validation robust score, and phone-validation worst-case reduction.

## Stop Condition
Stop after one full optimizer run and one result review.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: offline optimizer and replay ranking
- Important parameters: current persisted best config
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Setup Command
None.

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode full`

## Procedure
1. Inspect the current best config.
2. Run the full optimizer once.
3. Review the winning candidate and decide whether hardware validation is justified.

## Expected Failure Mode
The full search does not improve the current replay frontier.

## Artifacts
- `runs/sim_optimization.json`
- `runs/sim_optimization.log`

## Results
- The pass was interrupted before completion.
- No new offline winner was produced.
- The current best simulation winner remains the refined narrowband profile from the prior pass.

## Decision
- `discard`

## Conclusion
- The retry did not move the offline frontier.

## Next Step
Use the current refined candidate as the best offline reference and look for a narrower search or a different ranking signal.

## Notes
This is a bounded retry of the interrupted follow-up pass.
