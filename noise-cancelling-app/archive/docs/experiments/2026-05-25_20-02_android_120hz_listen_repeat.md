# Experiment: Android 120 Hz listen repeat

## Status
- done

## Purpose
Repeat the human-listenable 120 Hz Android tone test after the successful 1000 Hz confirmation, to see whether the original low-frequency test is still audible in the same setup.

## Hypothesis
If we rerun the 120 Hz tone at the same amplitude and connection state, then the tone will remain audible enough for a human listener to notice it, because the phone output path is now known to work.

## Control
- Same connected LG phone
- Same app build and UI state
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same `--listen` flow

## Variable
- Tone frequency (`120 Hz`)

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the tone is still not clearly audible, then low-frequency audibility on this phone remains weak and should be treated as a device/output limitation rather than a runner problem.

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
3. Run the smallest meaningful test.
4. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The tone is still only a snap or is not clearly audible, even though the phone app remains connected and responsive.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Run dir: `runs/phone_noise_lab/20260525-200256`

Measured summary:
- `tone_mag_delta_db`: `-1.3888382750809924`
- `wideband_delta_db`: `0.483995982903636`

Artifacts:
- `runs/phone_noise_lab/20260525-200256/config.json`
- `runs/phone_noise_lab/20260525-200256/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-200256/mic_recording.wav`
- `runs/phone_noise_lab/20260525-200256/report.json`
- `runs/phone_noise_lab/20260525-200256/phone_noise_lab_summary.svg`

## Decision
- repeat

## Conclusion

The repeat 120 Hz listen test completed end to end on the connected LG phone. The mic metrics show a much weaker tone response than the 1000 Hz diagnostic pass, which is consistent with 120 Hz being harder to reproduce or hear on this device.

## Next Step

If the goal is human audibility at 120 Hz, the next move is to adjust the output path or loudness rather than the runner. If the goal is just to verify the workflow, this run already confirms it.

## Notes
- The app is currently on the expected `phone-noise-source` screen with `http://127.0.0.1:8765`, `Connect`, and `Audio primed`.
- The previous 1000 Hz pass confirmed the tone path works; this run is specifically about whether 120 Hz is still audible in the same setup.
