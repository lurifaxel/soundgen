# Experiment: LG 180 Hz 214 deg family search

## Status
- `failed`
- Start time: 2026-06-24 14:26 UTC
- End time: 2026-06-24 14:33 UTC

## Purpose
Search the strongest remaining positive near-miss family from the June 6 history.

## Hypothesis
If the `214.658 deg` family is real, a bounded grid around it may survive the final hold and clear the source-only gate.

## Control
The failed `63.511 deg` family and the earlier near-miss branches.

## Variable
Run a bounded `180 Hz` grid around the `214.658 deg` family.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit `214.658 deg` family, source-only final hold, calibrated gate review
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers
- Commit hash: `e5ef573`
- Hardware check: phone testbed already prepared and heartbeat-verified

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_214deg_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_214deg_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.006,0.008956,0.011 --search-phases-deg 204,214.658,225 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.008956 --seed-phase-deg 214.658 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 2.0 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.25 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run the bounded `214.658 deg` family search.
2. Check whether the final hold and gate both pass.
3. If it fails, widen to a broader class.

## Expected Failure Mode
The family may still need more than one bounded pass to stabilize.

## Artifacts
- `runs/lg_180hz_214deg_family_search/.../report.json`
- `runs/lg_180hz_214deg_family_search/.../replay_report.json`

## Results
- The best confirmed candidate was `0.006 @ 204.0°`.
- The confirmation mean was `0.0 dB`.
- The final hold reduction was `0.0 dB`.
- The predictive tracker reported stale telemetry and fell back 19 times.
- The success gate failed on reduction.

## Decision
- `discard`

## Conclusion
- This family is flat on the current testbed and does not justify more hardware.
- The hardware moved shortly before this run, so the flat result may be geometry-sensitive.

## Next Step
Widen the search class again instead of reusing this basin.
