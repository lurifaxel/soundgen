# Experiment: LG 180 Hz 349 deg family search

## Status
- `failed`
- Start time: 2026-06-24 14:05 UTC
- End time: 2026-06-24 14:06 UTC

## Purpose
Search the strongest remaining `180 Hz` near-miss family from the June 6 short-window results.

## Hypothesis
If the `349.68 deg` family is real, a small bounded grid around it may survive the final hold better than the `183 deg` or `201.983 deg` basins.

## Control
The failed `201.983 deg` and `183.1605 deg` families.

## Variable
Run a bounded `180 Hz` grid around the `349.68 deg` near-miss family.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit `349.68 deg` family, source-only final hold, calibrated gate review
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers
- Commit hash: `1c593fd`
- Hardware check: phone testbed already prepared and heartbeat-verified

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_349deg_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_349deg_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.020,0.026763,0.030 --search-phases-deg 330,349.6826,10 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.026763 --seed-phase-deg 349.6826 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 1.0 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.25 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Run the bounded `349.68 deg` family search.
2. Check whether the final hold and gate both pass.
3. If it fails, widen beyond this family too.

## Expected Failure Mode
The candidate may only look good in the short confirmation window.

## Artifacts
- `runs/lg_180hz_349deg_family_search/.../report.json`
- `runs/lg_180hz_349deg_family_search/.../replay_report.json`

## Results
- The best short-window candidate was extremely strong, but it did not survive confirmation.
- The confirmed candidate at `0.02 @ 10 deg` failed at `-30.135015739762206 dB`.
- The final hold ended at `-38.635079235781255 dB` tone reduction and `-31.22966934431998 dB` RMS reduction.
- The success gate failed on reduction and instant worsening.
- The tracker ended on a tone-above-best relock freeze.

## Decision
- `discard`

## Conclusion
- This family looked strong in the short window, but it collapsed in confirmation and hold.

## Next Step
Widen the search class beyond the current near-miss set.
