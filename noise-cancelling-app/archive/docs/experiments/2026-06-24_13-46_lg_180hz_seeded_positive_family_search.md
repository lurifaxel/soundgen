# Experiment: LG 180 Hz seeded positive family search

## Status
- `failed`
- Start time: 2026-06-24 13:46 UTC
- End time: 2026-06-24 13:49 UTC

## Purpose
Search a new `180 Hz` candidate family seeded from an older positive confirmable run instead of the current dead replay basin.

## Hypothesis
If the search starts from the older positive seed and allows a bounded SPSA refinement, it may produce a source-only-positive final hold that survives the current gate.

## Control
The current replay-family benchmark basin that still fails source-only final-hold reduction.

## Variable
Run a direct 180 Hz quiet-spot search from the older seeded family with a bounded SPSA refinement pass.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded search run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: 180 Hz quiet-spot search
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit 180 Hz seed from the older positive family, SPSA refinement, source-only final hold
- Source settings: JBL Flip 5, `--source-amplitude 0.04`
- Anti-noise settings: MacBook Pro Speakers, anti amplitude seeded by the search
- Commit hash: `5fd7180`
- Hardware check: phone testbed must be prepped and heartbeat-verified before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/lg_180hz_seeded_positive_family_search_prep --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --mac-output "MacBook Pro Speakers" --route-mac-output --start-phone-server --start-phone-metro --launch-phone-app --enable-mic-meter`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_seeded_positive_family_search --source-frequency-hz 180 --source-amplitude 0.04 --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.000928 --search-phases-deg 201.983 --spsa-rounds 6 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.000928 --seed-phase-deg 201.983 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 5 --final-hold-sec 5 --final-hold-segment-sec 1 --final-hold-relock-rounds 0 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.004 --final-hold-predictive-min-confidence-db 0.25 --final-hold-predictive-min-stability-score 0.0 --final-hold-predictive-complex-gain 0.75 --final-hold-anti-floor 0.03 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Prepare the phone testbed.
2. Run the seeded 180 Hz quiet-spot search.
3. Inspect the final hold reduction and gate the resulting report.

## Expected Failure Mode
The older positive seed still collapses during the final hold.

## Artifacts
- `runs/lg_180hz_seeded_positive_family_search/.../report.json`
- `runs/lg_180hz_seeded_positive_family_search/.../replay_report.json`

## Results
- The SPSA pass collapsed to a candidate with `0.0` amplitude at confirmation.
- Final hold reduction was `-34.210037646024546 dB`.
- The success gate failed on reduction and instant worsening.

## Decision
- `discard`

## Conclusion
- A single seeded SPSA pass was not enough to preserve the older positive family.

## Next Step
Try a broader explicit grid around the older positive seed before giving up on that basin.
