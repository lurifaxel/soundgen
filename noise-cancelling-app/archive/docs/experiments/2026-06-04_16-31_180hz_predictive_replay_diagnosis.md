# Experiment: 180 Hz predictive replay diagnosis

## Status
- `running`
- Start time: 2026-06-04:16-31-00
- End time:

## Purpose
Replay the recorded 180 Hz predictive hold offline with shorter scoring windows so we can determine whether the control loop is chasing stale telemetry, averaging too long, or updating in the wrong direction.

## Hypothesis
If the current control law has a real signal to work with, then shorter-window replay should show a measurable improvement or at least a changing metric across the hold. If the telemetry is frozen, the replay will show identical control and candidate windows.

## Control
The recorded 180 Hz predictive hold artifacts from the live hardware run.

## Variable
Replay window size and the offline scoring aggregation used on the hold telemetry.

## Primary Metric
Windowed tone reduction and replayed candidate updates from the recorded hold.

## Stop Condition
Stop after one offline replay pass. If the windowed replay shows improvement, keep tuning the update rule; if the control and candidate windows are identical, treat telemetry staleness as the failure mode.

## Setup
- Device(s): none, offline replay only
- Signal type: recorded `180 Hz` predictive hold telemetry
- Control path: saved `phone_mic_samples.jsonl` from the live hold run
- Important parameters: `--phase final_hold_predictive`, `--control-phase final_control_predictive`, short replay windows
- Source settings: recorded `JBL Flip 5` / `MacBook Pro Speakers` run
- Anti-noise settings: recorded run artifacts only
- Commit hash: current working tree
- Hardware check: not required for offline replay

## Setup Command
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search --phase final_hold_predictive --control-phase final_control_predictive --window-sec 1.0`

## Run Command
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search --phase final_hold_predictive --control-phase final_control_predictive --window-sec 1.0`

## Procedure
1. Inspect the recorded 180 Hz hold artifacts.
2. Run the offline replay with short scoring windows.
3. Compare the windowed control and candidate metrics.
4. Inspect the replay report for a concrete failure mode or improvement.

## Expected Failure Mode
The replay shows identical control and candidate telemetry windows, proving the current update rule has no changing signal to exploit.

## Artifacts
- `runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search/report.json`
- `runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/20260604-141236_phone_quiet_spot_search/replay/` (to be written)

## Results
The replayed 180 Hz hold did not show any meaningful improvement from the current update rule. With a 1-second replay window, the script produced 30 paired windows and found that the control and candidate telemetry were identical to full precision in every replay window. The replay report therefore marks the failure mode as `candidate and control telemetry are identical to full precision in every replay window`, which is a concrete signal that the controller has no changing measurement signal to exploit in this run.

## Decision
- `stop`

## Conclusion
The current 180 Hz predictive controller cannot improve this replayed hold as written because the replayed control and candidate telemetry are flat and identical. That means the issue is not just bad tuning; the update rule is being fed a signal that does not change between the control and hold windows in the recorded run.

## Next Step
Use this replay result to redesign the controller input signal or the scoring path before changing hardware or the harness.
