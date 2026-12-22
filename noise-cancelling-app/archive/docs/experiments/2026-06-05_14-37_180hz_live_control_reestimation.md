# Experiment: 180 Hz live control re-estimation

## Status
- `done`
- Start time: 2026-06-05 14:37 UTC
- End time: 2026-06-05 14:39 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: software-only estimator rerun
- phase 2: inspect the refreshed direct anti-tone candidate

## Purpose
Recompute the 180 Hz secondary-path estimate against the newest live control WAV from the most recent direct-seed run, to see whether the refreshed software-only candidate is better than the stale calibration seed.

## Hypothesis
If the stale calibration report is the main reason the direct seed was too weak or poorly scaled, then re-running the estimator on the newest live control WAV will produce a stronger direct anti-tone candidate that is closer to the real live geometry and should validate better in the next bounded run.

## Control
- Same secondary-path estimator family
- Same 180 Hz geometry
- Same live control WAV source

## Variable
- The source-control WAV used for the software-only estimator search is the newest live control artifact instead of the older static calibration artifact

## Primary Metric
Predicted residual tone reduction and direct anti-tone candidate amplitude/phase from the estimator report.

## Stop Condition
Stop once the new estimator report is produced and the candidate is inspected; if it improves materially, use it for the next hardware validation.

## Setup
- Device(s): no new hardware run
- Signal type: 180 Hz tone
- Control path: `scripts/run_phone_secondary_path_calibration.py`
- Important parameters: newest live 180 Hz control WAV from the direct-seed run, same probe report, same window length
- Source settings: n/a
- Anti-noise settings: n/a
- Commit hash: pending
- Hardware check: none; this is software-only reuse of captured artifacts

## Setup Command
`./.venv/bin/python scripts/run_phone_secondary_path_calibration.py`

## Run Command
`./.venv/bin/python scripts/run_phone_secondary_path_calibration.py --probe-report runs/mac_tone_benchmark/round_03/probe/20260602-084721/secondary_path_report.json --source-report runs/phone_predictive_180hz/20260605-143428_phone_quiet_spot_search/report.json --frequency-hz 180 --window-sec 0.2 --output-dir runs/phone_secondary_path_calibration_live_reestimation`

## Procedure
1. Inspect the newest live 180 Hz control WAV path from the direct-seed run.
2. Re-run the secondary-path estimator on that control artifact.
3. Inspect the ranked estimator report and the direct anti-tone candidate.

## Expected Failure Mode
The refreshed estimator still produces a weak or tiny direct anti-tone candidate, which would mean the underlying estimate is not the main limitation.

## Artifacts
- `runs/phone_secondary_path_calibration_live_reestimation/report.json`

## Results
- Report: `runs/phone_secondary_path_calibration_live_reestimation/report.json`
- Best estimator: `hann_taper_fft`
- `residual_error_db = -30.8189518107919`
- Direct anti-tone candidate: `180 Hz`, `0.0005728400523206215`, `128.28781374627462 deg`

## Decision
- `promote`

## Conclusion
- The refreshed live control WAV produced the best estimator in this pass.
- The candidate is better anchored than the stale calibration seed.

## Next Step
- Use the refreshed estimator in the next hardware validation.

## Notes
This pass is software-only and exists to see whether the newest live control WAV changes the estimator enough to make the next validation more meaningful.
