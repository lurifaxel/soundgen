# Experiment: Raw Audio Predictive Scoring

## Status
- `done`
- Start time: 2026-06-04 16:42:00
- End time:   2026-06-04 16:42:00

## Purpose
Replace the coarse 180 Hz predictive feedback with a shorter-window score derived from uploaded raw audio.

## Hypothesis
If the controller scores control and candidate windows from raw WAV artifacts instead of heartbeat telemetry, then the replay and hold metrics will stop collapsing to identical values when the underlying audio differs.

## Control
Existing heartbeat-based telemetry and the current 180 Hz predictive loop.

## Variable
Raw-audio scoring from uploaded WAV artifacts, plus replay helpers that can inspect those WAVs directly.

## Primary Metric
Tone-band reduction in dB from raw audio, compared between control and candidate windows.

## Stop Condition
Stop when the raw-audio helper is covered by tests and the full test suite passes.

## Setup
- Device(s): Mac test harness, phone artifact path, real WAV artifacts already checked into `runs/`
- Signal type: recorded 180 Hz sweep/hold audio
- Control path: raw WAV analysis via `src.phone_noise_lab.summarize_raw_audio_band`
- Important parameters: 180 Hz tone bin, uploaded raw-capture WAVs
- Source settings: no new hardware run
- Anti-noise settings: no new hardware run
- Commit hash: pending
- Hardware check: not required for this code-only change

## Setup Command
None. This was a code-only change.

## Run Command
```bash
./.venv/bin/python -m pytest tests/test_phone_noise_lab.py tests/test_phone_quiet_spot_search.py tests/test_replay_phone_predictive_controller.py -q
./.venv/bin/python -m pytest tests/ -q
```

## Procedure
1. Read the existing replay and raw-capture paths.
2. Add a shared raw-audio scoring helper.
3. Thread raw-audio scores into the quiet-spot hold path.
4. Add tests that read real recorded WAV artifacts.
5. Verify the targeted tests and the full suite.

## Expected Failure Mode
The helper cannot load real WAVs, or the replay still collapses control and candidate scores.

## Artifacts
- `src/phone_noise_lab.py`
- `scripts/run_phone_quiet_spot_search.py`
- `scripts/replay_phone_140hz_controller.py`
- `tests/test_phone_noise_lab.py`
- `tests/test_phone_quiet_spot_search.py`
- `tests/test_replay_phone_predictive_controller.py`
- `runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep/report.json`

## Results
- Raw-audio scoring helper added.
- Replay helper can summarize real WAV artifacts.
- Raw-audio tests pass against real recorded files.
- Full suite passed: `95 passed, 1 skipped`.
- Report-only replay on [runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_sine_null_sweep/20260604-133022_phone_sine_null_sweep/report.json) shows raw control and candidate captures diverge:
  - `raw_capture_identical = false`
  - `rms_reduction_db = -5.93481684496939`
  - `tone_reduction_db = -1.921983268684929`
- That proves the replay path can see a real signal change from recorded WAVs instead of collapsing to identical telemetry.

## Decision
- `promote`

## Conclusion
The predictive path now has a raw-audio-derived scoring primitive instead of relying only on heartbeat telemetry, and the replay can prove the control and candidate scores diverge on saved real audio.

## Next Step
Use the same helper in the next bounded predictive hold run, then inspect whether the controller improves on the raw-audio metric.

## Notes
The raw-audio helper currently uses the recorded tone bin from the WAV and keeps the telemetry path available as fallback.
