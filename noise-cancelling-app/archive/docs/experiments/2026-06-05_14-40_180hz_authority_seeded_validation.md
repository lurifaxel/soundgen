# Experiment: 180 Hz authority-seeded validation

## Status
- `done`
- Start time: 2026-06-05 14:40 UTC
- End time: 2026-06-05 14:41 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: launcher change to prefer authority-calibrated seed
- phase 2: bounded live validation using the authority-calibrated candidate

## Purpose
Validate the 180 Hz quiet-spot flow using the authority-calibrated seed candidate derived from the live authority report, while still keeping the secondary-path report in the loop as the estimator reference.

## Hypothesis
If the live authority report is the missing gain anchor, then the authority-seeded run will hold closer to the quiet spot than the direct-seed run because the candidate amplitude and phase are calibrated against the current device path.

## Control
- Same JBL / Mac / phone geometry
- Same raw-scored 180 Hz predictive flow
- Same quiet source floor and bounded tracker settings

## Variable
- The 180 Hz launcher prefers the authority-calibrated seed when one is available

## Primary Metric
Final hold raw-tone reduction vs source-only control, using raw WAV scoring.

## Stop Condition
Stop once the bounded validation completes and the final hold is scored, then decide whether the authority-calibrated candidate is usable or whether the tracker still needs more conservative tuning.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: quiet `0.04` source floor, raw-audio scoring, authority-calibrated seed preference
- Source settings: JBL Flip 5 at the current quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: pending
- Hardware check: verify the phone app is freshly relaunched and the raw capture path is still live before trusting the capture

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --authority-report runs/phone_predictive_180hz/20260605-142739_phone_quiet_spot_search/authority_calibration/20260605-142740_phone_source_authority/report.json`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The authority-calibrated seed still fails to hold the quiet spot, which would mean the tracker/authority balance is still the blocker.

## Artifacts
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.wav`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.json`

## Results
- Report: `runs/phone_predictive_180hz/20260605-142739_phone_quiet_spot_search/report.json`
- `success_gate.ok = false`
- `reduction_db = -16.313643763876527`
- `tone_reduction_db = -16.313643763876527`
- Authority seed: `180 Hz`, `0.0035061029571735705`, `347.59803821135733 deg`
- Tracker: `11` updates, `104` fallbacks, low-confidence freeze.

## Decision
- `tune`

## Conclusion
- The authority seed improved anchoring, but the hold still failed.
- The controller remains too unstable at 180 Hz.

## Next Step
- Move to the fresh authority refresh and fixed-hold isolation.

## Notes
This run intentionally prefers the authority-calibrated seed instead of the tiny direct anti-tone candidate from the secondary-path report.
