# Experiment: 180 Hz fresh authority seed validation

## Status
- `done`
- Start time: 2026-06-05 14:44 UTC
- End time: 2026-06-05 14:45 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: fresh authority report calibration
- phase 2: bounded live validation with the fresh authority-calibrated candidate

## Purpose
Validate the 180 Hz quiet-spot flow using the fresh authority-calibrated seed candidate from the new authority report, instead of the older stale report.

## Hypothesis
If the stale authority report was the main reason the seed candidate was poorly scaled, then the fresh authority-calibrated candidate will hold closer to the quiet spot than the older authority-seeded run because it uses the current gain and phase anchor.

## Control
- Same JBL / Mac / phone geometry
- Same raw-scored 180 Hz predictive flow
- Same quiet source floor and bounded tracker settings

## Variable
- The 180 Hz launcher uses the fresh 180 Hz authority report from the latest bounded diagnostic

## Primary Metric
Final hold raw-tone reduction vs source-only control, using raw WAV scoring.

## Stop Condition
Stop once the bounded validation completes and the final hold is scored, then decide whether the fresh authority-calibrated candidate is usable or whether the tracker still needs more conservative tuning.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: quiet `0.04` source floor, raw-audio scoring, fresh authority-calibrated seed preference
- Source settings: JBL Flip 5 at the quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: pending
- Hardware check: verify the phone app is freshly relaunched and the raw capture path is still live before trusting the capture

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --authority-report runs/phone_source_authority_fresh_180/20260605-144318_phone_source_authority/report.json`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The fresh authority-calibrated seed still fails to hold the quiet spot, which would mean the tracker/authority balance is still the blocker.

## Artifacts
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.wav`
- `runs/phone_predictive_180hz/.../prep/.../phone_raw_audio/*.json`

## Results
- Report: `runs/phone_predictive_180hz/20260605-144054_phone_quiet_spot_search/report.json`
- `success_gate.ok = false`
- `reduction_db = -36.62434832375067`
- `tone_reduction_db = -36.62434832375067`
- Fresh authority seed: `180 Hz`, `0.007479`, `311.393 deg`
- Tracker: `23` updates, `92` fallbacks, low-confidence freeze.

## Decision
- `discard`

## Conclusion
- The fresh authority seed was not enough for a stable hold.
- The tracker still drifted away from the seed.

## Next Step
- Isolate the fixed hold from predictive tracking.

## Notes
This run intentionally uses the fresh authority report captured at 180 Hz so the gain anchor is current rather than stale.
