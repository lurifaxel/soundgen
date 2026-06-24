# Experiment: LG 180 Hz 315 deg family search

## Status
- `done`
- Start time: 2026-06-24 14:51 UTC
- End time: 2026-06-24 15:00 UTC

## Purpose
Probe the strongest remaining moved-geometry local positive from the post-move benchmark.

## Hypothesis
If the `315 deg` basin is real, a bounded grid around the `0.015` to `0.018` candidate family may preserve positive source-only final-hold reduction.

## Control
The failed replay-family benchmark and the other dead 180 Hz families.

## Variable
Run a bounded `180 Hz` grid around the `315 deg` family from the post-move benchmark.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit `315 deg` family, source-only final hold, current moved geometry
- Hardware check: required before the search

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_315deg_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.012,0.015,0.018,0.021 --search-phases-deg 300,315,330 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.015 --seed-phase-deg 315 --confirmation-candidates 1 --confirmation-repeats 3 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 1 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 3.0 --final-hold-predictive-min-stability-score 0.25 --final-hold-predictive-complex-gain 0.5625 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run deterministic phone testbed prep.
2. Run the bounded 315-degree family search once.
3. Gate the resulting summary against source-only and canonical requirements.

## Expected Failure Mode
The local positive basin collapses when the hold is measured again.

## Artifacts
- `runs/lg_180hz_315deg_family_search/.../report.json`
- `runs/lg_180hz_315deg_family_search/.../replay_report.json`

## Results
- The best candidate settled on `0.021 @ 330.0°`.
- The confirmation mean was `-3.086668122417173 dB`.
- The final hold reduction was `9.300878625675843 dB`.
- The success gate passed.
- The gate screen selected the family summary.

## Decision
- `pass`

## Conclusion
- This is the strongest remaining moved-geometry family and the first clear source-only-positive basin.

## Next Step
Run a bounded benchmark smoke only for this family, then stop if it fails versus source-only.
