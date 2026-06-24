# Experiment: LG 180 Hz successful hold controller retest

## Status
- `failed`
- Start time: 2026-06-24 13:54 UTC
- End time: 2026-06-24 13:55 UTC

## Purpose
Retest the exact `180 Hz` hold controller that produced a true success gate in an older run.

## Hypothesis
If the hold controller matches the older successful configuration exactly, the final hold should survive the current testbed and produce a source-only-positive result.

## Control
The seeded grid and SPSA searches that failed to preserve the positive family.

## Variable
Use the older successful hold controller parameters without changing the seed point.

## Primary Metric
Final hold success gate status and source-only reduction.

## Stop Condition
Stop after one bounded run and one report review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: 180 Hz quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit 180 Hz seed, exact older successful hold controller, source-only final hold
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers
- Commit hash: `d60f255`
- Hardware check: phone testbed is already prepared and heartbeat-verified

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_seeded_positive_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_successful_hold_controller_retest --source-frequency-hz 180 --source-amplitude 0.04 --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.000927502 --search-phases-deg 201.983 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.000927502 --seed-phase-deg 201.983 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 1.0 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.25 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run the exact successful hold controller configuration.
2. Check whether the success gate still passes.
3. If it passes, feed the result through the source-only gate and consider hardware promotion.

## Expected Failure Mode
The old successful controller no longer survives the current testbed.

## Artifacts
- `runs/lg_180hz_successful_hold_controller_retest/.../report.json`

## Results
- Success gate failed.
- Final hold reduction was `-7.160312851215579 dB`.
- Final score reduction was `-3.4332308728300873 dB`.
- The candidate failed both reduction and instant-worsening checks.

## Decision
- `discard`

## Conclusion
- Matching the older controller exactly was not enough on the current testbed.

## Next Step
Move to a different 180 Hz family instead of recycling the same basin.
