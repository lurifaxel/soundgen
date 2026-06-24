# Experiment: LG 180 Hz seeded positive family grid search

## Status
- `failed`
- Start time: 2026-06-24 13:49 UTC
- End time: 2026-06-24 13:52 UTC

## Purpose
Probe a broader explicit grid around the older positive `180 Hz` seed after the seeded SPSA pass collapsed.

## Hypothesis
If the older positive seed is a real family and not a fluke, a small explicit grid around it should recover a positive source-only final hold.

## Control
The seeded SPSA pass that collapsed back to a failing final hold.

## Variable
Run a broader explicit grid around the older positive `180 Hz` seed.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded grid search and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: 180 Hz quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit 180 Hz seed, explicit grid around the older positive family, source-only final hold
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers
- Commit hash: `5fd7180`
- Hardware check: phone testbed is already prepared and heartbeat-verified

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_seeded_positive_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_seeded_positive_family_grid_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.0005,0.000928,0.0015 --search-phases-deg 180,201.983,225,240 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.000928 --seed-phase-deg 201.983 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 5 --final-hold-sec 5 --final-hold-segment-sec 1 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.004 --final-hold-predictive-min-confidence-db 0.25 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.75 --final-hold-anti-floor 0.03 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run the explicit grid around the older positive seed.
2. Check the best confirmed candidate.
3. Compare the final hold against source-only and canonical.

## Expected Failure Mode
The older positive seed still fails when the final hold is measured under the current testbed conditions.

## Artifacts
- `runs/lg_180hz_seeded_positive_family_grid_search/.../report.json`
- `runs/lg_180hz_seeded_positive_family_grid_search/.../replay_report.json`

## Results
- Grid points around the older positive seed showed some local source-only improvements in the short search windows.
- The best confirmed candidate was `0.0005 @ 201.983°`, but it still confirmed at `-0.6036575352064517 dB`.
- Final hold reduction was `-32.107475717478394 dB`.
- The success gate failed on reduction and instant worsening.

## Decision
- `discard`

## Conclusion
- The older positive family does not survive the current final-hold testbed as a source-only-positive candidate.

## Next Step
Search a different candidate basin instead of reusing this seed family.
