# Experiment: 180 Hz report-driven seed validation

## Status
- `done`
- Start time: 2026-06-05 14:26 UTC
- End time: 2026-06-05 14:29 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: code wiring and test coverage
- phase 2: bounded live validation with the report-derived seed

## Purpose
Validate the 180 Hz quiet-spot flow using the estimator-derived direct anti-tone candidate from the secondary-path calibration report instead of the old self-calibrated seed path.

## Hypothesis
If the report-derived seed is a better initial anti-tone than the self-calibrated branch, then the raw-scored 180 Hz validation will improve relative to the current direct seed behavior because the live run starts closer to the calibrated anti-tone direction.

## Control
- Same JBL / Mac / phone geometry
- Same raw-scored 180 Hz predictive flow
- Same quiet source floor and bounded tracker settings

## Variable
- Seed source comes from the saved secondary-path calibration report rather than the live self-calibration branch

## Primary Metric
Final hold raw-tone reduction vs source-only control, using raw WAV scoring.

## Stop Condition
Stop once the bounded validation completes and the final hold is scored, then decide whether the report-derived seed should replace the old seed path or whether the controller still needs a tighter update rule.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: quiet `0.04` source floor, raw-audio scoring, report-derived seed from the saved secondary-path calibration report
- Source settings: JBL Flip 5 at the current quiet `0.04` generated source level
- Anti-noise settings: MacBook Pro Speakers at the current known audible system volume
- Commit hash: `c1634dd`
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
The report-derived seed still fails to hold the quiet spot, which would mean the controller/authority balance is still the blocker.

## Artifacts
- `runs/phone_predictive_180hz/20260605-142739_phone_quiet_spot_search/report.json`
- `runs/phone_predictive_180hz/20260605-142739_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-142844_cb9766bb_final_control_predictive_180hz.wav`
- `runs/phone_sine_null_sweep/20260604-112018_phone_sine_null_sweep/prep/20260604-112019_phone_testbed_setup/phone_raw_audio/raw_20260605-142915_7cea728e_final_hold_predictive_180hz.wav`

## Results
- The wrapper used the saved secondary-path calibration report as the seed source.
- The report-derived candidate started from the direct anti-tone seed, but the bounded live run still failed.
- Best raw-scored grid candidate: `-72.62897586160065 dBFS`
- Best raw-scored local control for that grid candidate: `-73.67115719604436 dBFS`
- Final hold raw-scored tone: `-68.16722754888357 dBFS`
- Final hold raw-scored local control: `-84.4808713127601 dBFS`
- Final hold raw-tone reduction vs local control: `-16.313643763876527 dB`
- Final hold `reduction_db`: `-6.730241790128112 dB`
- Final hold `tone_reduction_db`: `-16.313643763876527 dB`
- Tracker summary: `update_count = 11`, `fallback_count = 104`, `last_update_reason = low_confidence`

## Decision
- `tune`

## Conclusion
- The report-derived seed path is now wired correctly, but it does not by itself fix the `180 Hz` hold.
- The current blocker remains controller / authority stability rather than seed discovery.

## Next Step
- Tighten the controller or authority balance around the report-derived `180 Hz` seed, or change the tracker update rule if the low-confidence freezes remain dominant.

## Notes
The goal of this run is to see whether the estimator-derived anti-tone candidate is a better live seed than the earlier self-calibrated or fixed seeds.
