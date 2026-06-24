# Experiment: LG 180 Hz 124 deg family search

## Status
- `done`
- Start time: 2026-06-24 15:14 UTC

## Purpose
Search a materially different `180 Hz` family seeded from the June 6 replay matrix instead of the dead basins already tested.

## Hypothesis
If the `124.4036 deg` family is real, a bounded grid around it may preserve source-only-positive final-hold reduction on the moved setup.

## Control
The failed `315 deg` moved-geometry smoke and the other dead 180 Hz families.

## Variable
Run a bounded `180 Hz` grid around the `124.40362791284637 deg` replay family.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit `124.4036 deg` family, source-only final hold, calibrated gate review
- Hardware check: required before the search run

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_124deg_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.0001804,0.0003608,0.0025 --search-phases-deg 114,124.4036,134 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.0025 --seed-phase-deg 124.4036 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 1 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 3.0 --final-hold-predictive-min-stability-score 0.25 --final-hold-predictive-complex-gain 0.5625 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run deterministic phone testbed prep.
2. Run the single bounded search once.
3. Build a gate-readable summary from the resulting report.
4. Screen the summary through the calibrated gate.

## Expected Failure Mode
The replay-derived `124.4036 deg` family still does not hold after a fresh rerun.

## Artifacts
- `runs/lg_180hz_124deg_family_search/.../report.json`
- `runs/lg_180hz_124deg_family_search/.../summary.json`

## Results
- The best bounded cell was `0.00018 @ 114 deg`.
- Confirmation for that cell was flat at `0.0 dB`.
- The final predictive hold finished at `7.476354411712116 dB` tone reduction.
- The success gate passed.
- The gate-readable summary was selected by the calibrated gate screen.
- A dedicated smoke on the selected branch later failed.

## Decision
- `advance`

## Conclusion
- The `124.4036 deg` family is the first moved-geometry branch to look promising, but it was not durable in a dedicated smoke.

## Next Step
Search a materially different `180 Hz` family offline.
