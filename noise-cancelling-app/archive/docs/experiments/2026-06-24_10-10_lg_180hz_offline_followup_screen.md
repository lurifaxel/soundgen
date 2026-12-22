# Experiment: LG 180 Hz offline follow-up screen

## Status
- `completed`
- Start time: 2026-06-24 10:10 UTC
- End time: 2026-06-24 10:10 UTC

## Purpose
Check whether the post-smoke offline refresh can improve the promoted LG `default` candidate.

## Hypothesis
A fresh quick screen around the promoted profile will find a better valid candidate or prove that the current winner is still the best available offline option.

## Control
The promoted offline winner from the earlier quick screen.

## Variable
Run `tests/optimize_sim.py --mode quick` again after the hardware feedback.

## Primary Metric
Simulation `robust_score`, threshold pass status, and whether the new best candidate clears the previous valid winner.

## Stop Condition
Stop after one quick optimization run.

## Setup
- Device(s): Mac simulation only
- Signal type: ANC simulation scenarios
- Control path: `tests/optimize_sim.py`
- Hardware check: not required

## Setup Command
None.

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode quick`

## Procedure
1. Rerun the quick optimizer once.
2. Compare the selected config against the current valid winner.
3. Keep the current winner if the new screen does not improve it.

## Expected Failure Mode
The follow-up screen does not beat the current valid offline winner.

## Artifacts
- `runs/sim_optimization.json`

## Results
- The screen did not produce a better valid winner than the promoted offline candidate.
- The saved `best` block no longer cleared its validation thresholds.
- The follow-up screen did not justify another hardware promotion.

## Decision
- `reject`

## Conclusion
- The current promoted offline winner remains the best valid offline candidate so far.

## Next Step
Use the current valid offline winner as the candidate for the next hardware or search loop.
