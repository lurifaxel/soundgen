# Experiment: LG default-source hold-margin sweep

## Status
- `planned`
- Start time: 2026-06-18:12-13-00
- End time:

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 0 min 0 s

## Purpose
Search a small set of final-hold parameter combinations to find a more stable candidate for the LG `default` benchmark.

## Hypothesis
If the sweep compares a few conservative predictive hold profiles with the same canonical comparator, then one candidate will produce a stable positive gain more often than ad hoc tuning, because the current blocker is volatility.

## Control
- Same LG `default` source.
- Same 180 Hz geometry.
- Same report schema.
- Same canonical benchmark wrapper.

## Variable
- Predictive confidence threshold.
- Predictive horizon.
- Final-hold relock count.

## Primary Metric
- Candidate minus canonical final-hold reduction mean in dB.

## Stop Condition
- Stop if no candidate shows a positive aggregate gain in the sweep.
- Stop if the benchmark schema regresses.
- Stop if a candidate clearly dominates and can be promoted to the confirmation benchmark.

## Setup
- LG H870 `default` source path.
- JBL Flip 5 source output.
- MacBook Pro Speakers anti output.
- 180 Hz source tone.
- Canonical hold-margin comparator.
- Commit hash: `1d9326e`
- Hardware check: use the current LG phone chain and the same Mac audio devices as the accepted benchmark.

## Setup Command
- `./.venv/bin/python scripts/run_lg_default_hold_margin_sweep.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Run Command

## Procedure
1. Run the sweep over a small set of candidate hold profiles.
2. Compare candidate-vs-canonical deltas for each profile.
3. Pick the best profile for a confirmation run if one emerges.

## Expected Failure Mode
- The sweep confirms that the current geometry is too volatile for a small parameter tweak to fix.

## Artifacts
- `runs/lg_default_hold_margin_sweep/.../summary.json`
- `runs/lg_default_hold_margin_sweep/.../report.json`

## Results

## Decision

## Conclusion

## Next Step

## Notes
- This is a search step, not a final claim.
