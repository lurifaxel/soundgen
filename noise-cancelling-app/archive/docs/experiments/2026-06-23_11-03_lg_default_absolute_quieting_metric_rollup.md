# Experiment: LG default absolute quieting metric rollup

## Status
- `done`
- Start time: 2026-06-23 11:03 UTC
- End time:   2026-06-23 11:03 UTC

## Purpose
Expose absolute source-only quieting directly in the LG hold benchmark summary.

## Hypothesis
If the benchmark reports source-only baseline reduction explicitly, the next goal can target real quieting instead of only canonical deltas.

## Control
- Existing LG hold benchmark summary and replay-driven controller path.

## Variable
- Add a baseline-minus-candidate RMS reduction rollup to the benchmark summary.

## Primary Metric
- `baseline_minus_candidate_final_hold_reduction_db.mean`

## Stop Condition
- Stop after one summary rollup change and test update.

## Setup
- Device(s): none, offline metric change only
- Signal type: existing benchmark summaries
- Control path: `scripts/run_lg_default_hold_margin_benchmark.py`
- Commit hash: `fd41d5e`
- Hardware check: none

## Setup Command
None.

## Run Command
None.

## Procedure
1. Inspect the benchmark summary contract.
2. Add the absolute baseline reduction field.
3. Update the unit test.

## Expected Failure Mode
The new metric remains negative, showing the controller is still not quieter than source-only.

## Artifacts
- `scripts/run_lg_default_hold_margin_benchmark.py`
- `tests/test_lg_default_hold_margin_benchmark.py`

## Results
- The benchmark summary now reports `baseline_minus_candidate_final_hold_reduction_db`.
- The current candidate does not yet beat source-only baseline on absolute RMS reduction.

## Decision
- `promote`

## Conclusion
The metric is now explicit, and the next goal can measure real quieting directly.

## Next Step
Use the new metric to search for a controller that achieves a stronger source-only RMS reduction.

## Notes
The new metric is negative for the current candidate, which is the right signal for the next search.
