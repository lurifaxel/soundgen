# Experiment: Android 1000 Hz listen repeat

## Status
- done

## Purpose
Repeat the clearly audible 1000 Hz Android tone test to confirm that the phone output path remains audible across back-to-back runs.

## Hypothesis
If we rerun the 1000 Hz tone at the same amplitude and connection state, then the tone will remain clearly audible to the human listener, because the previous 1000 Hz pass proved the phone can play a strong audible tone.

## Control
- Same connected LG phone
- Same app build and UI state
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same `--listen` flow

## Variable
- Tone frequency (`1000 Hz`)

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the tone is no longer clearly audible, then the earlier audible pass was likely state- or setup-sensitive rather than a stable audio path.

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
- The tone becomes much weaker or disappears, which would suggest the audible 1000 Hz result was not stable.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Run dir: `runs/phone_noise_lab/20260525-200402`

Measured summary:
- `tone_mag_delta_db`: `16.022399757632545`
- `wideband_delta_db`: `1.6919973010185316`

Artifacts:
- `runs/phone_noise_lab/20260525-200402/config.json`
- `runs/phone_noise_lab/20260525-200402/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-200402/mic_recording.wav`
- `runs/phone_noise_lab/20260525-200402/report.json`
- `runs/phone_noise_lab/20260525-200402/phone_noise_lab_summary.svg`

## Decision
- repeat

## Conclusion

The 1000 Hz tone is repeatable and remains clearly audible enough for the listener. This confirms the phone output path is stable when the app is in the correct state and the run is actively connected.

## Next Step

If the goal is audible diagnostics, 1000 Hz is a stable check. If the goal is the actual low-frequency experiment, return to 120 Hz with this same verified state and accept that it may be much less audible by ear.

## Notes
- The app is on the expected `phone-noise-source` screen with `http://127.0.0.1:8765`, `Connect`, and `Audio primed`.
- The prior 1000 Hz pass was clearly audible; this is a repeatability check.
