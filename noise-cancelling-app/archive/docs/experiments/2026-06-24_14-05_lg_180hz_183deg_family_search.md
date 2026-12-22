# Experiment: LG 180 Hz 183 deg family search

## Status
- `failed`
- Start time: 2026-06-24 14:02 UTC
- End time: 2026-06-24 14:04 UTC

## Purpose
Search a materially different `180 Hz` candidate family seeded from the later `183.1605 deg` near-miss instead of the dead `201.983 deg` basin.

## Hypothesis
If the later `183 deg` family is real, a bounded grid around it should produce a source-only-positive final hold that survives the calibrated gate.

## Control
The dead `201.983 deg` basin and its failed retests.

## Variable
Run a bounded `180 Hz` grid around the later `183.1605 deg` family.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit later `183.1605 deg` family, source-only final hold, calibrated gate review
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers
- Commit hash: `1c593fd`
- Hardware check: phone testbed should be prepared and heartbeat-verified before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_183deg_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_183deg_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.0007,0.0008816,0.0010 --search-phases-deg 171,183.1605,195 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.0008816 --seed-phase-deg 183.1605 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.0015 --final-hold-predictive-min-confidence-db 0.5 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.25 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Prepare the phone testbed.
2. Run the bounded `183 deg` family search.
3. Check whether the final hold and gate both pass.

## Expected Failure Mode
The later family may still collapse during the final hold.

## Artifacts
- `runs/lg_180hz_183deg_family_search/.../report.json`
- `runs/lg_180hz_183deg_family_search/.../replay_report.json`

## Results
- The best short-window candidate confirmed at `-3.3001879448567806 dB`.
- The final hold ended at `-0.46366538132983237 dB` tone reduction and `-1.2170529190220876 dB` RMS reduction.
- The success gate failed on reduction and instant worsening.
- The tracker froze repeatedly on stale telemetry near the end of the hold.

## Decision
- `discard`

## Conclusion
- The later `183 deg` family was different, but it still collapsed on the hold.

## Next Step
Widen the search class beyond these two narrow basins.
