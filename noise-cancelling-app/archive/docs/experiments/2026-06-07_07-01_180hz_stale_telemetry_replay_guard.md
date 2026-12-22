# Experiment: 180 Hz stale telemetry replay guard

## Status
- `done`
- Start time: 2026-06-07:07-01-00
- End time:   2026-06-07:07-01-00

- tracker change: about 10 min

## Purpose
Prevent the 180 Hz tracker from applying repeated updates from one stale telemetry measurement.

## Hypothesis
If repeated telemetry timestamps are rejected, then replay will reduce overshoot while keeping the first valid update.

## Control
The saved `20260606-154817` predictive hold stays fixed.

## Variable
The tracker now rejects repeated `phone_updated_utc` and telemetry timestamp pairs.

## Primary Metric
Replay update count, stale sample count, and final candidate amplitude.

## Stop Condition
Stop after one replay pass on the fixed saved hold.

## Setup
- Device(s): none, software-only replay
- Signal type: saved 180 Hz phone telemetry
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `--window-sec 0`, `--min-confidence-db 0.5`
- Source settings: saved `JBL Flip 6` geometry
- Anti-noise settings: saved MacBook anti path
- Commit hash: current working tree before commit
- Hardware check: not required

## Setup Command
None.

## Run Command
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search --phase final_hold_predictive --control-phase final_control_predictive --window-sec 0 --min-confidence-db 0.5 --output-dir runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/replay_current_tracker`

## Procedure
1. Confirm the saved hold repeats one telemetry timestamp.
2. Add stale telemetry rejection.
3. Replay the current tracker on the same saved hold.
4. Compare replay updates and final amplitude.

## Expected Failure Mode
The tracker still updates on every repeated sample, or rejects the first valid sample.

## Artifacts
- `runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/replay_current_tracker/replay_report.json`

## Results
- Saved samples: `117`
- Unique telemetry keys: `1`
- `replayed_update_count = 1`
- `stale_sample_count = 116`
- `fallback_count = 116`
- `final_amplitude = 0.0016551757712750833`
- `final_phase_deg = 210.47947392601907`

## Decision
- `promote`

## Conclusion
The tracker should not repeatedly integrate the same phone telemetry point.

## Next Step
Compare this conservative replay against a run with fresh per-sample telemetry when one exists.

## Notes
This is a stability guard, not proof of live cancellation.
