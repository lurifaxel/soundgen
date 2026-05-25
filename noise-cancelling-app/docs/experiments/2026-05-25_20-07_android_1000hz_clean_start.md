# Experiment: Android 1000 Hz clean start

## Status
- done

## Purpose
Check whether the 1000 Hz tone is still clearly audible when the phone app is launched from a clean killed state.

## Hypothesis
If the app is relaunched from scratch and we rerun the 1000 Hz tone with the same connected LG phone, then the tone will again be clearly audible to the human listener, because the previous audible 1000 Hz result should be reproducible from a clean app start.

## Control
- Same connected LG phone
- Same app build and UI state after relaunch
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same `--listen` flow

## Variable
- Fresh app launch after the app was killed

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the tone is not clearly audible, then the 1000 Hz pass is not stable enough to use as a baseline and should be treated as a diagnostic-only result.

## Setup
- Device(s): LG_H870 Android phone + Mac
- Signal type: single tone
- Control path: `adb reverse tcp:8765 tcp:8765`
- Important parameters: `--listen`, `--frequency-hz 1000`, `--tone-amplitude 0.2`
- Commit hash: `af4e16d`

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
3. Relaunch the app from scratch.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The tone is much weaker or not audible, which would suggest the prior audible pass was state-sensitive rather than a stable baseline.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Run dir: `runs/phone_noise_lab/20260525-200830`

Measured summary:
- `tone_mag_delta_db`: `83.30846897783026`
- `wideband_delta_db`: `18.425381550657384`

Artifacts:
- `runs/phone_noise_lab/20260525-200830/config.json`
- `runs/phone_noise_lab/20260525-200830/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-200830/mic_recording.wav`
- `runs/phone_noise_lab/20260525-200830/report.json`
- `runs/phone_noise_lab/20260525-200830/phone_noise_lab_summary.svg`

## Decision
- repeat

## Conclusion

The clean-start 1000 Hz run completed successfully and strongly activated the measurement path. Human audibility still depends on the listener, but the phone and runner were both behaving correctly from a fresh launch.

## Next Step

Use this as the clean-start diagnostic baseline only. If the goal is the actual experiment tone, return to 120 Hz from the same clean start.

## Notes
- The app was killed before this run, so the screen is back at the launcher and needs a fresh start.
- This note is about the clean-start 1000 Hz check, not the earlier repeat runs.
- The app is now reopened and waiting in the expected `phone-noise-source` screen.
