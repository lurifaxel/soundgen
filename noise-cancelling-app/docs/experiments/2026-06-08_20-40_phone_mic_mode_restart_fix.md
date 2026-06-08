# Phone Mic Mode Restart Fix

## Purpose
Make the mic mode explorer exercise the current code, not a stale already-running phone server.

## Hypothesis
The explorer was still reusing an older healthy server process, so the new `mic_config` support never reached the phone app.

## Setup
- Branch: `android-mic-mode-explorer-17474467297641293761`
- Explorer: `scripts/run_phone_mic_mode_explorer.py`
- Prep: `scripts/prepare_phone_testbed.py`
- Shared server: `scripts/phone_noise_lab_server.py`

## Procedure
- Add a restart path for the phone noise lab server.
- Make the explorer request a fresh server start.
- Verify the command payload preserves `mic_config`.

## Success Criteria
- The explorer starts a fresh server process.
- The active mic source is no longer silently forced to `default`.
- Focused tests pass.

## Artifacts
- `scripts/prepare_phone_testbed.py`
- `scripts/run_phone_mic_mode_explorer.py`
- `tests/test_phone_mic_mode_explorer.py`
- `tests/test_phone_noise_lab_server.py`

## Results
- Focused tests pass.
- The explorer now requests `--restart-phone-server`.
- The prep script can stop processes on the server port and start a fresh one.

## Conclusion
The repeated `default` results were consistent with a stale server process.

## Next Step
Rerun the mic mode explorer on the real device and confirm whether any source other than `default` is actually supported.
