# Experiment: Android 120 Hz listen from scratch

## Status
- done

## Purpose
Verify the 120 Hz listen test after a clean app restart, since the app was killed after the last failed audible check.

## Hypothesis
If the app is relaunched from scratch and we rerun the 120 Hz tone with the same connected LG phone, then the run will complete cleanly and the tone will behave the same way as the other 120 Hz tests, because the runner and phone state are being reset together.

## Control
- Same connected LG phone
- Same app build and UI state after relaunch
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same `--listen` flow

## Variable
- Fresh app relaunch before the run

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the tone still cannot be heard, treat 120 Hz on this phone as not a reliable human-listening baseline, even though the run may still complete.

## Setup
- Device(s): LG_H870 Android phone + Mac
- Signal type: single tone
- Control path: `adb reverse tcp:8765 tcp:8765`
- Important parameters: `--listen`, `--frequency-hz 120`, `--tone-amplitude 0.2`
- Commit hash: `af4e16d`

## Run Command
```bash
cd /Users/axel/Dev/soundgen/noise-cancelling-app
.venv/bin/python scripts/run_phone_noise_lab_measurement.py \
  --input-device 1 \
  --listen \
  --frequency-hz 120 \
  --tone-amplitude 0.2
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Relaunch the app from scratch if needed.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The tone is still not audible by ear, even though the app and runner are fresh.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Run dir: `runs/phone_noise_lab/20260525-200601`

Measured summary:
- `tone_mag_delta_db`: `28.44518848148369`
- `wideband_delta_db`: `0.5663201005630327`

Artifacts:
- `runs/phone_noise_lab/20260525-200601/config.json`
- `runs/phone_noise_lab/20260525-200601/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-200601/mic_recording.wav`
- `runs/phone_noise_lab/20260525-200601/report.json`
- `runs/phone_noise_lab/20260525-200601/phone_noise_lab_summary.svg`

## Decision
- repeat

## Conclusion

The clean-relaunch 120 Hz run completed and produced usable artifacts. It was still not a convincing human-audible baseline by ear, even though the measurement path worked.

## Next Step

Treat 120 Hz as the actual experimental tone and continue tuning only if the goal is ear audibility; otherwise, use 1000 Hz only as a diagnostic check.

## Notes
- The app had been killed before this run, so the screen is back at the launcher and needs a fresh start.
- This note is specifically about the clean relaunch path, not the earlier repeat run.
