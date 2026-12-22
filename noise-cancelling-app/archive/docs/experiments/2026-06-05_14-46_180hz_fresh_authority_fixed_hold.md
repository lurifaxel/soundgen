# Experiment: 180 Hz fresh authority fixed hold

## Status
- `done`
- Start time: 2026-06-05 14:46 UTC
- End time: 2026-06-05 14:47 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: bounded live fixed-hold comparison
- phase 2: inspect whether the fresh authority candidate survives without predictive tracking

## Purpose
Check whether the fresh authority-calibrated 180 Hz candidate is actually good on its own, without letting the predictive tracker pull it away from the seed.

## Hypothesis
If the tracker is the main source of degradation, then a fixed-hold run on the fresh authority candidate will perform noticeably better than the predictive-tracked run because the candidate stays at the authority-calibrated phase/amplitude instead of drifting under low-confidence updates.

## Control
- Same JBL / Mac / phone geometry
- Same raw-scored 180 Hz flow
- Same quiet source floor
- Same fresh authority-calibrated candidate

## Variable
- Predictive tracking is disabled for the final hold

## Primary Metric
Final hold raw-tone reduction vs source-only control, using raw WAV scoring.

## Stop Condition
Stop once the fixed-hold run completes and the final hold is scored, then decide whether the tracker should be reworked or whether the candidate itself is still too weak.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: quiet `0.04` source floor, raw-audio scoring, fresh authority-calibrated seed
- Source settings: JBL Flip 5 at the quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: pending
- Hardware check: verify the phone app is freshly relaunched and the raw capture path is still live before trusting the capture

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/phone_quiet_spot_search_fresh_authority_fixed_hold --source-frequency-hz 180 --source-amplitude 0.04 --skip-source-calibration --skip-authority-seed --search-frequencies-hz 180 --search-mode grid --search-amplitudes 0.00383258 --search-phases-deg 73.8069 --spsa-rounds 0 --baseline-sec 1 --score-sec 1 --score-raw-capture --seed-frequency-hz 180 --seed-amplitude 0.00383258 --seed-phase-deg 73.8069 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1 --final-hold-sec 30 --final-hold-segment-sec 5 --final-hold-relock-rounds 0 --final-hold-raw-capture --final-hold-predictive-track false --interleave-control`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The fixed-hold candidate still fails, which would mean the authority candidate itself is not enough and the current geometry needs a different calibration path.

## Artifacts
- `runs/phone_quiet_spot_search_fresh_authority_fixed_hold/20260605-144715_phone_quiet_spot_search/report.json`
- `runs/phone_quiet_spot_search_fresh_authority_fixed_hold/20260605-144715_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/*.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/*.json`

## Results
- Report: `runs/phone_quiet_spot_search_fresh_authority_fixed_hold/20260605-144715_phone_quiet_spot_search/report.json`
- `success_gate.ok = false`
- `reduction_db = -0.6720577413347399`
- `tone_reduction_db = -0.6720577413347399`
- `interleave_control = true`
- `final_hold_predictive_track = false`
- Candidate: `180 Hz`, `0.00383258`, `73.8069 deg`

## Decision
- `discard`

## Conclusion
- The fresh authority candidate did not hold even without predictive tracking.
- The geometry still needs a better calibrated path.

## Next Step
- Revisit the calibration path or the physical geometry.

## Notes
This run isolates the fresh authority candidate from the predictive tracker so we can tell whether the tracker or the candidate is the main blocker.
