# Experiment: 180 Hz direct seed validation

## Status
- `done`
- Start time: 2026-06-05 14:33 UTC
- End time: 2026-06-05 14:37 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: direct-seed wiring and tests
- phase 2: bounded live validation of the report-derived anti-tone candidate

## Purpose
Validate the report-derived direct anti-tone candidate from the secondary-path calibration report without letting authority self-calibration or the grid search replace it.

## Hypothesis
If the report-derived candidate is good enough on its own, then a direct-seed live run will produce a better raw-scored hold than the previous search-based run because the hold starts from the calibrated anti-tone itself rather than a nearby search winner.

## Control
- Same JBL / Mac / phone geometry
- Same raw-scored 180 Hz predictive flow
- Same quiet source floor and bounded tracker settings

## Variable
- The 180 Hz launcher skips authority-seed injection and uses the report-derived direct anti-tone candidate as the only search candidate

## Primary Metric
Final hold raw-tone reduction vs source-only control, using raw WAV scoring.

## Stop Condition
Stop once the bounded validation completes and the final hold is scored, then decide whether the direct anti-tone candidate is usable as-is or whether the tracker/authority balance still needs tuning.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: quiet `0.04` source floor, raw-audio scoring, direct report-derived seed only
- Source settings: JBL Flip 5 at the current quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: pending
- Hardware check: verify the phone app is freshly relaunched and the raw capture path is still live before trusting the capture

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The direct anti-tone candidate still fails to hold the quiet spot, which would mean the candidate itself is not good enough or the live tracker is still destabilizing it.

## Artifacts
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.wav`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.json`

## Results
- Report: `runs/phone_predictive_180hz/20260605-143428_phone_quiet_spot_search/report.json`
- `success_gate.ok = false`
- `reduction_db = -18.501654978892404`
- `tone_reduction_db = -18.501654978892404`
- Best candidate: `180 Hz`, `0.000928`, `201.983 deg`
- Tracker: `4` updates, `113` fallbacks, low-confidence freeze.

## Decision
- `discard`

## Conclusion
- The report-derived direct seed did not hold.
- The final hold stayed worse than control.

## Next Step
- Try the refreshed estimator or authority seed path.

## Notes
This run intentionally skips authority-seed injection so the report-derived candidate is the actual live seed under test.
