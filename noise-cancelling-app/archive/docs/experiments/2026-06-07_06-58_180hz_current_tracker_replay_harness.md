# Experiment: 180 Hz current tracker replay harness

## Status
- `done`
- Start time: 2026-06-07:06-58-00
- End time:   2026-06-07:06-58-00

- replay harness update: about 10 min

## Purpose
Make saved-artifact tracker replay use the same current tracker path as the live 180 Hz hold.

## Hypothesis
If replay uses the live tracker builder and preserves target-band telemetry, then saved replay will expose tracker updates without hardware.

## Control
The saved `20260606-154817` predictive hold artifacts stay fixed.

## Variable
The replay harness now uses the live tracker builder and tolerates missing raw WAVs.

## Primary Metric
`replayed_update_count`, `fallback_count`, and final candidate amplitude on saved telemetry.

## Stop Condition
Stop after one replay pass on the fixed saved run.

## Setup
- Device(s): none, software-only replay
- Signal type: saved 180 Hz phone telemetry
- Control path: `scripts/replay_phone_140hz_controller.py`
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
1. Preserve single-sample target-band telemetry in replay summaries.
2. Route replay through the live continuous tracker builder.
3. Skip missing raw WAV and missing complex-coefficient paths.
4. Run the replay on the fixed saved hold.

## Expected Failure Mode
Replay still freezes, saturates amplitude, or cannot run without live hardware.

## Artifacts
- `runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/replay_current_tracker/replay_report.json`

## Results
- `sample_count = 117`
- `replayed_update_count = 117`
- `fallback_count = 0`
- `final_amplitude = 0.08862779843568538`
- `final_phase_deg = 220.8175785853398`
- `complex_step_max_update_magnitude = 0.00075`
- `raw_capture_pairs = 0`

## Decision
- `promote`

## Conclusion
The replay harness can now evaluate the current live tracker on saved telemetry without hardware.

## Next Step
Use this replay harness to compare the next tracker rule against the same fixed saved run.

## Notes
The raw WAV paths in this saved run are stale, so this pass is telemetry replay only.
