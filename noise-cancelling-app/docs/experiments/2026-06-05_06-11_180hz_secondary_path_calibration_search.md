# Experiment: 180 Hz secondary-path calibration search

## Status
- `running`
- Start time: 2026-06-05 06:11:00 UTC
- End time: 

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and artifact review: pending
- software-only estimator search: pending
- short validation planning: pending

## Purpose
Estimate the Mac-to-phone secondary path for the current `180 Hz` quiet-spot geometry and turn the saved probe artifacts into a bounded anti-tone candidate.

## Hypothesis
If we rank multiple secondary-path estimators over the same saved probe and control artifacts, then one estimator will produce a more plausible direct anti-tone candidate than the others because the phone-mic raw audio contains enough information to distinguish the probe methods.

## Control
The same saved probe report, source-only control WAV, and `180 Hz` target frequency.

## Variable
The secondary-path estimator method and its derived anti-tone candidate.

## Primary Metric
Residual error between each estimator and the full-IR reference estimate, plus the predicted residual tone score for the direct anti-tone candidate.

## Stop Condition
Stop when the software-only search returns a finite ranked estimator report, a bounded direct anti-tone candidate, and a clear best method or failure reason.

## Setup
- Device(s): saved Mac probe artifacts plus a saved phone source-only control report
- Signal type: `180 Hz` tone
- Control path: software-only replay/calibration helper
- Important parameters: `window_sec=0.2`, probe report IR from `runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json`
- Source settings: source-only control WAV from `runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json`
- Anti-noise settings: bounded candidate amplitude and phase derived from the estimator report
- Commit hash: pending
- Hardware check: no new hardware run yet; this is software-only over saved artifacts

## Setup Command
`./.venv/bin/python scripts/run_phone_secondary_path_calibration.py --probe-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --source-report runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json --frequency-hz 180 --window-sec 0.2 --output-dir runs/phone_secondary_path_calibration_test`

## Run Command
Same as the setup command above.

## Procedure
1. Inspect the saved probe and source-control artifacts.
2. Run the secondary-path calibration helper on the saved reports.
3. Rank the estimator methods and inspect the best anti-tone candidate.
4. Add tests around the chosen estimator behavior before changing the live controller.

## Expected Failure Mode
The estimator methods all collapse to the same value or produce an anti-tone candidate that is too tiny or inconsistent to be useful.

## Artifacts
- `runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json`
- `runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_ir.npy`
- `runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/report.json`
- `runs/phone_secondary_path_calibration_test/report.json`

## Results
The helper ranked the saved `180 Hz` probe artifacts against the source-only control WAV and selected `hann_taper_fft` as the best estimator.

Key outputs:
- `best_estimator.name = hann_taper_fft`
- `best_estimator.residual_error_db = -30.8189518107919`
- `best_estimator.phase_consistency_deg = 14.614888198532782`
- `best_estimator.magnitude_consistency_db = 2.036222236844928`
- `direct_anti_tone_candidate.amplitude = 0.0009275016835808594`
- `direct_anti_tone_candidate.phase_deg = 201.98264954683677`
- `source_control_score.tone_mag_dbfs = -83.27974697034651`

The result is bounded and finite, but it is still only a software-only calibration estimate until a short hardware validation is run.

## Decision
- `promote`

## Conclusion
The estimator search is now test-covered and produces a stable best method from the saved artifacts.

## Next Step
Promote the calibrated secondary-path candidate into the next bounded `180 Hz` validation step, starting from the software-selected estimator and direct anti-tone.

## Notes
The helper should stay software-only until the estimator ranking is stable and test-covered.
