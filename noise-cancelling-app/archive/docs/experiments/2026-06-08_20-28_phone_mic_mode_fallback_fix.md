# Phone Mic Mode Fallback Fix

## Purpose
Check whether the Android mic mode explorer was really applying non-default audio sources.

## Hypothesis
The explorer was silently falling back to `default` because the server dropped `mic_config`.

## Setup
- Branch: `android-mic-mode-explorer-17474467297641293761`
- Explorer: `scripts/run_phone_mic_mode_explorer.py`
- Server: `scripts/phone_noise_lab_server.py`
- Phone app: `mobile/phone-noise-source/App.js`

## Procedure
- Inspect the explorer report from `runs/phone_mic_mode_explorer/20260608-202230_phone_mic_mode_explorer/report.json`.
- Trace the mic-meter command from the server into the phone app.
- Restore `mic_config` in the server command payload.
- Add regression tests for command preservation.

## Success Criteria
- The command payload preserves `mic_config.audio_source`.
- The app can report the requested source instead of silently defaulting.
- Focused tests pass.

## Artifacts
- `runs/phone_mic_mode_explorer/20260608-202230_phone_mic_mode_explorer/report.json`
- `scripts/phone_noise_lab_server.py`
- `tests/test_phone_noise_lab_server.py`

## Results
- The server was dropping `mic_config` before the command reached the app.
- The report showed `active_mic_config.audio_source = default` for every requested mode.
- The server now preserves `mic_config`.
- Focused tests pass.

## Conclusion
The explorer had a silent fallback bug, not just an unsupported-mode issue.

## Next Step
Rerun the explorer and confirm whether unsupported sources still fall back to `default`.
