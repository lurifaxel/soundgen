# Experiment: LG 180 Hz post-move baseline recheck

## Status
- `failed`
- Start time: 2026-06-24 14:37 UTC
- End time: 2026-06-24 14:38 UTC

## Purpose
Re-establish the current LG baseline after the hardware move before treating the newest 180 Hz flat result as final evidence.

## Hypothesis
If the hardware move changed the geometry, a fresh baseline will show whether the current setup still matches the recorded comparator behavior.

## Control
The most recent LG source-only and canonical baseline summaries.

## Variable
Run the deterministic LG default-source baseline wrapper on the moved setup.

## Primary Metric
Final-hold reduction versus source-only control, plus canonical comparison.

## Stop Condition
Stop after one bounded baseline run and one report review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: LG `default` source tone
- Control path: `scripts/run_lg_default_source_cancellation_baseline.py`
- Important parameters: current moved geometry, deterministic prep, source-only baseline
- Hardware check: required before the baseline run

## Run Command
`./.venv/bin/python scripts/run_lg_default_source_cancellation_baseline.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Run the deterministic phone testbed prep.
2. Execute the bounded baseline wrapper once.
3. Compare the new summary against the existing gate assumptions.

## Expected Failure Mode
The moved geometry no longer matches the older baseline comparator.

## Artifacts
- `runs/lg_default_source_cancellation_baseline/.../summary.json`
- `runs/lg_default_source_cancellation_baseline/.../report.json`

## Results
- The fresh baseline confirmed the current moved setup is still not producing useful source-only final-hold reduction.
- `final_hold_reduction_mean_db` was `0.0 dB`.
- `success_gate_ok` was `false`.
- The best confirmed candidate was `0.02 @ 330.0°`.

## Decision
- `discard`

## Conclusion
- The moved geometry still needs a new candidate family before any more hardware promotion work.

## Next Step
Resume offline family screening with the refreshed comparator, then choose a materially different candidate basin.
