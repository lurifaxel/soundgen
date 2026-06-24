# Experiment: LG 180 Hz 124 deg candidate smoke

## Status
- `done`
- Start time: 2026-06-24 15:24 UTC

## Purpose
Run one bounded hardware smoke on the `124.4036 deg` branch after it cleared the calibrated gate screen.

## Hypothesis
If the `124.4036 deg` branch is real, a fresh bounded hold should stay source-only positive on the moved setup.

## Control
The earlier `124.4036 deg` family search and the replay-derived dead basins.

## Variable
Run a single bounded candidate-only smoke centered on the `124.4036 deg` family.

## Primary Metric
Final hold reduction versus source-only control at `180 Hz`.

## Stop Condition
Stop after one bounded smoke run and one gate review.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: `180 Hz` quiet-spot smoke
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: explicit `124.4036 deg` candidate, no grid sweep, source-only final hold
- Hardware check: already verified for the current phone session

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/lg_180hz_124deg_candidate_smoke --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.003163007364907229 --search-phases-deg 138.39562627246346 --spsa-rounds 0 --baseline-sec 1.0 --score-sec 1.0 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.003163007364907229 --seed-phase-deg 138.39562627246346 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-control-sec 0 --final-hold-sec 5 --final-hold-segment-sec 5 --final-hold-relock-rounds 1 --final-hold-predictive-track --final-hold-raw-capture --final-hold-predictive-horizon-sec 0.2 --final-hold-predictive-amplitude-step 0.003 --final-hold-predictive-min-confidence-db 3.0 --final-hold-predictive-min-stability-score 0.25 --final-hold-predictive-complex-gain 0.5625 --target-reduction-db 5.0 --required-success-sec 5.0 --interleave-control`

## Procedure
1. Reuse the prepared phone testbed.
2. Run the single bounded smoke once.
3. Build a gate-readable summary from the resulting report.
4. Screen the summary through the calibrated gate.

## Expected Failure Mode
The narrow smoke fails to stay positive once rerun from a fresh baseline.

## Artifacts
- `runs/lg_180hz_124deg_candidate_smoke/.../report.json`
- `runs/lg_180hz_124deg_candidate_smoke/.../summary.json`

## Results
- The confirmation was flat at `0.0 dB`.
- The final hold failed the success gate.
- The run ended with missing telemetry and no valid reduction.

## Decision
- `reject`

## Conclusion
- The branch did not reproduce in a dedicated smoke.

## Next Step
Return to offline family search.
