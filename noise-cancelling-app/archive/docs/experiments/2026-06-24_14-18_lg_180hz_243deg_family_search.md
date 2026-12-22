# Experiment: LG 180 Hz 243 deg family search

## Status
- `failed`
- Start time: 2026-06-24 14:18 UTC
- End time: 2026-06-24 14:11 UTC

## Purpose
Search the closest remaining near-zero `180 Hz` hold miss from the June 6 history.

## Hypothesis
If the `243.548 deg` family is real, a bounded grid around it may move the final hold above zero and through the source-only gate.

## Control
The failed `183 deg` and `349 deg` families.

## Variable
Run a bounded `180 Hz` grid around the `243.548 deg` near-miss family.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit `243.548 deg` family, source-only final hold, calibrated gate review
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers
- Commit hash: `e5ef573`
- Hardware check: phone testbed already prepared and heartbeat-verified

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_243deg_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_243deg_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.015,0.020009,0.025 --search-phases-deg 233,243.548,254 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.020009 --seed-phase-deg 243.548 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 1.0 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.25 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run the bounded `243.548 deg` family search.
2. Check whether the final hold and gate both pass.
3. If it fails, widen beyond the current near-miss set.

## Expected Failure Mode
The near-zero hold miss still does not hold under the current testbed.

## Artifacts
- `runs/lg_180hz_243deg_family_search/.../report.json`
- `runs/lg_180hz_243deg_family_search/.../replay_report.json`

## Results
- The `243.548 deg` family did not recover the near-zero hold miss.
- The best confirmation was `-11.179805447659781 dB`.
- The final hold ended at `-15.169654629360679 dB`.
- The success gate failed on reduction.

## Decision
- `discard`

## Conclusion
- The near-zero hold miss was not stable in the current testbed.

## Next Step
Move to the next distinct near-zero family.
