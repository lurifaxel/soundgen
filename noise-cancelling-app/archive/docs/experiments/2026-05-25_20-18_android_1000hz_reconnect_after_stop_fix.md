# Experiment: Android 1000 Hz reconnect after stop fix

## Status
- done

## Purpose
Verify that the phone app can recover from a stopped Mac server and still play a later 1000 Hz tone without restarting the app.

## Hypothesis
If the stop-latch bug is fixed, then the app will keep polling after the previous run ends and will reconnect to the next Mac server instance, allowing a later 1000 Hz run to be audible without restarting the app.

## Control
- Same connected LG phone
- Same app build and UI state
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same `--listen` flow

## Variable
- Server restart between runs, while keeping the phone app open

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the app does not reconnect or the later tone is not audible, the stop-latch fix is incomplete.

## Setup
- Device(s): LG_H870 Android phone + Mac
- Signal type: single tone
- Control path: `adb reverse tcp:8765 tcp:8765`
- Important parameters: `--listen`, `--frequency-hz 1000`, `--tone-amplitude 0.2`
- Commit hash: `1e12d0b`

## Run Command
```bash
cd /Users/axel/Dev/soundgen/noise-cancelling-app
.venv/bin/python scripts/run_phone_noise_lab_measurement.py \
  --input-device 1 \
  --listen \
  --frequency-hz 1000 \
  --tone-amplitude 0.2
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run one 1000 Hz pass.
4. Stop the Mac runner.
5. Run another 1000 Hz pass without restarting the phone app.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The app stays disconnected after the server restarts, or the later run remains quiet.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
First run dir: `runs/phone_noise_lab/20260525-201921`
- `tone_mag_delta_db`: `75.83940337426205`
- `wideband_delta_db`: `4.195137029722247`

Second run dir: `runs/phone_noise_lab/20260525-201952`
- `tone_mag_delta_db`: `72.99998292596348`
- `wideband_delta_db`: `2.1099603335173924`

Artifacts:
- `runs/phone_noise_lab/20260525-201921/config.json`
- `runs/phone_noise_lab/20260525-201921/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-201921/mic_recording.wav`
- `runs/phone_noise_lab/20260525-201921/report.json`
- `runs/phone_noise_lab/20260525-201921/phone_noise_lab_summary.svg`
- `runs/phone_noise_lab/20260525-201952/config.json`
- `runs/phone_noise_lab/20260525-201952/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-201952/mic_recording.wav`
- `runs/phone_noise_lab/20260525-201952/report.json`
- `runs/phone_noise_lab/20260525-201952/phone_noise_lab_summary.svg`

## Decision
- promote

## Conclusion
- Removing the stop latch fixed the real issue: the phone app keeps polling after a run ends, reconnects to the next Mac server instance, and can play a later 1000 Hz tone without restarting the app.
- The repeated runs were strong enough to be treated as audible/working.

## Next Step
- Keep the polling behavior and stop-latch removal. If needed, add a small reconnect status hint in the UI, but do not reintroduce a permanent "run complete" latch.

## Notes
- The earlier behavior came from the app permanently stopping its state polling after a stop command.
- The first and second runs above were executed in the same app session without restarting the phone app.
