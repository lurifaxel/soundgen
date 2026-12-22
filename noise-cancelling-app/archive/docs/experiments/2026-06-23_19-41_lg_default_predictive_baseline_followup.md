# Experiment: LG default predictive baseline follow-up

## Status
- `planned`
- Start time: 2026-06-23 19:41 UTC
- End time:   

## Purpose
Test whether predictive final-hold tracking improves the live LG `default` benchmark.

## Hypothesis
If the benchmark uses predictive final-hold tracking with the current refined stability settings, the five-round live reduction will improve because the controller can re-center during hold drift.

## Control
The current LG default acceptance benchmark without predictive tracking.

## Variable
Enable predictive final-hold tracking and keep the rest of the baseline path unchanged.

## Primary Metric
Five-round mean final-hold reduction on the live LG benchmark.

## Stop Condition
Stop after one bounded benchmark run and one result review.

## Setup
- Device(s): LG H870 and MacBook Pro, with JBL Flip 5 source output
- Signal type: LG `default` source tone
- Control path: phone/Mac benchmark wrapper
- Important parameters: predictive final-hold tracking, current refined min-confidence and stability settings
- Source settings: JBL Flip 5, source amplitude per baseline script
- Anti-noise settings: MacBook Pro Speakers, known audible system volume from prep
- Commit hash: current worktree
- Hardware check: verify the JBL source and phone heartbeat through deterministic prep first

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_lg_default_source_cancellation_baseline.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --final-hold-predictive-track --final-hold-predictive-min-stability-score 0.25`

## Procedure
1. Prepare the phone testbed.
2. Verify the JBL and phone heartbeat are healthy.
3. Run the bounded benchmark once.
4. Review whether the live five-round mean improves.

## Expected Failure Mode
Predictive tracking does not beat the current live benchmark, or it adds instability.

## Artifacts
- `runs/lg_default_source_cancellation_baseline/.../summary.json`
- `runs/lg_default_source_cancellation_baseline/.../report.json`

## Results
Pending.

## Decision
- `repeat`

## Conclusion
Pending.

## Next Step
Run the deterministic prep and then the predictive benchmark.

## Notes
This is aimed at the live final-hold problem, not a broader search rewrite.
