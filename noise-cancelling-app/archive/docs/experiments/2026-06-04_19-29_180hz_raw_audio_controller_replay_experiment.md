# Experiment: 180 Hz complex tone-error controller replay

## Status
- `done`
- Start time: 2026-06-04 19:29:00
- End time:   2026-06-04 19:29:00

## Purpose
Build and validate a short-window complex tone-error signal for the 180 Hz predictive hold, then replay the controller against recorded real runs before any new hardware validation.

## Hypothesis
If the controller scores a centered short WAV window and uses the complex tone coefficient directly, then replay will show a real control/candidate separation and reveal whether the update rule can move in the right direction.

## Control
Existing 180 Hz replay path and recorded hardware artifacts.

## Variable
Short-window raw-audio extraction, complex tone-error updates, and raw-audio-based replay scoring.

## Primary Metric
Tone-band reduction in dB between control and candidate raw-audio windows.

## Stop Condition
Stop after extractor verification, replay coverage, and a parameter sweep that either improves the replayed raw-audio metric or clearly shows the control law cannot converge.

## Setup
- Device(s): recorded 180 Hz WAVs from the JBL Flip 5 / MacBook Pro Speakers / Android phone runs
- Signal type: 180 Hz tone
- Control path: `src/phone_noise_lab.py` and `scripts/replay_phone_140hz_controller.py`
- Important parameters: centered short raw window, replay-only parameter sweep
- Source settings: recorded hardware runs, no new playback
- Anti-noise settings: recorded hardware runs, no new playback
- Commit hash: working tree only at the time of note creation
- Hardware check: none; replay-only software pass

## Setup Command
Replay-only Python commands against the recorded reports and WAVs.

## Run Command
- `./.venv/bin/python -m pytest tests/test_phone_noise_lab.py tests/test_phone_quiet_spot_search.py tests/test_replay_phone_predictive_controller.py -q`
- `./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search --output-dir runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/replay_short_window`
- `./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep --output-dir runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep/replay_short_window`

## Procedure
1. Implement a short-window raw-audio extractor that returns tone magnitude and phase from a real WAV.
2. Use the same centered short-window score in replay.
3. Replay the 180 Hz final hold and sweep raw window length on recorded captures.

## Expected Failure Mode
The current control law still fails even when the raw window is shortened.

## Artifacts
- `src/phone_noise_lab.py`
- `scripts/replay_phone_140hz_controller.py`
- `tests/test_phone_noise_lab.py`
- `tests/test_phone_quiet_spot_search.py`
- `tests/test_replay_phone_predictive_controller.py`
- `runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/replay_short_window/replay_report.json`

## Results
- The extractor returns finite tone magnitude and phase from real recorded WAVs.
- The centered short window on the 180 Hz final hold is stable enough to inspect.
- Replay now works for both sweep-style reports and the 180 Hz final-hold report shape.
- The controller can now compute a bounded complex tone-error update from the rescored raw capture pair.
- The replay and tests both confirm the new controller code is wired to the raw-audio path instead of heartbeat telemetry.
- On the 180 Hz final hold, the short-window replay still shows the candidate worse than control:
  - `tone_reduction_db = -32.94401157851132` at `200 ms`
  - sweeping raw windows from `50 ms` to `1 s` still kept tone reduction negative
- The software-only replay loop is validated end to end by the test suite, not by hardware.

## Decision
- `discard`

## Conclusion
Short-window raw-audio replay is working, but it does not rescue the current 180 Hz control law. The failure is in the controller update rule, not in the lack of a usable raw-audio signal.

## Next Step
Switch from window tuning to a different update rule, likely closer to a complex tone-error controller.

## Notes
The strongest evidence came from the 180 Hz final-hold report, which now replays directly from `final_score.local_control_score.raw_capture` and `final_score.raw_capture`.
