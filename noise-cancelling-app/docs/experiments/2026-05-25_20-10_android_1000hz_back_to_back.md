# Experiment: Android 1000 Hz back-to-back

## Status
- done

## Purpose
Verify that the 1000 Hz tone can be run repeatedly without restarting the Android app.

## Hypothesis
If we run the same 1000 Hz listen test again while leaving the app open, then the tone will still be clearly audible and the run will complete normally, because the app should preserve its primed state and recover the next command cleanly.

## Control
- Same connected LG phone
- Same app build and UI state
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same `--listen` flow

## Variable
- No app restart between runs

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the tone becomes much weaker or fails to start, then repeated commands are not stable without a restart.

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
3. Run the smallest meaningful test.
4. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The repeated run is much weaker, or the app does not recover from the previous stop state.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Run dir: `runs/phone_noise_lab/20260525-201020`

Measured summary:
- `tone_mag_delta_db`: `2.0528879239951046`
- `wideband_delta_db`: `4.390876803109734`

Artifacts:
- `runs/phone_noise_lab/20260525-201020/config.json`
- `runs/phone_noise_lab/20260525-201020/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-201020/mic_recording.wav`
- `runs/phone_noise_lab/20260525-201020/report.json`
- `runs/phone_noise_lab/20260525-201020/phone_noise_lab_summary.svg`

## Decision
- repeat

## Conclusion

The app successfully handled another 1000 Hz run without a restart. The measurement path stayed alive, but the repeated audible result needs the listener's report to confirm whether it still sounded clearly the same.

## Next Step

If the goal is repeatability, this shows the app can run back-to-back. If the goal is consistent human audibility, the next check is whether the repeated pass still sounded clearly audible to you.

## Notes
- The app is still open after the previous 1000 Hz run.
- The current command pane shows the previous `stop` command, which is expected between runs.
