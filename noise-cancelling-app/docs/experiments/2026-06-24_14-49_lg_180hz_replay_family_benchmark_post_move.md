# Experiment: LG 180 Hz replay family benchmark post move

## Status
- `failed`
- Start time: 2026-06-24 14:41 UTC
- End time: 2026-06-24 14:49 UTC

## Purpose
Re-run the strongest replay-selected `180 Hz` family on the moved setup and check whether it now clears the source-only gate.

## Hypothesis
If the replay-selected family is still viable after the hardware move, the bounded five-round benchmark should stay source-only positive.

## Control
The earlier replay-family benchmark from the unmoved setup.

## Variable
Run the replay-selected family benchmark once on the moved setup.

## Primary Metric
Five-round mean final-hold reduction versus source-only control.

## Stop Condition
Stop after one bounded benchmark run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: LG `default` source tone
- Control path: `scripts/run_lg_180hz_replay_family_benchmark.py`
- Important parameters: replay-selected family from the 20260618 matrix, current moved geometry, source-only gate review
- Hardware check: required before the benchmark run

## Run Command
`./.venv/bin/python scripts/run_lg_180hz_replay_family_benchmark.py --replay-report runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay_matrix/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/lg_180hz_replay_family_benchmark_post_move`

## Procedure
1. Run the deterministic phone testbed prep inside the benchmark wrapper.
2. Execute the bounded five-round benchmark once.
3. Screen the produced summary through the calibrated gate.

## Expected Failure Mode
The replay-selected family stays canonical-positive but source-only negative on the moved setup.

## Artifacts
- `runs/lg_180hz_replay_family_benchmark_post_move/.../summary.json`
- `runs/lg_180hz_replay_family_benchmark_post_move/.../report.json`

## Results
- The five-round candidate mean final-hold reduction was `0.28848480629867196 dB`.
- The candidate-minus-canonical mean was `0.7088174529807709 dB`.
- The source-only mean was `-13.075213239607645 dB`.
- The calibrated gate rejected the summary on source-only reduction.

## Decision
- `discard`

## Conclusion
- The replay-selected family is still not a safe promotion path after the geometry move.

## Next Step
Keep searching for a materially different source-only-positive family.
