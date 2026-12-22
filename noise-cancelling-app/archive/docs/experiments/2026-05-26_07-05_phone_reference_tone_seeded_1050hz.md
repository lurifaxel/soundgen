# Experiment: tone-seeded phone-reference feedforward at 1050 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check whether the current tone-seeded, path-aware phone-reference controller can still work on a tone that is only slightly different from the known good 1000 Hz case.

## Hypothesis
If the controller waits for the live `play_tone` command, uses the exact phone WAV as its reference signal, and applies the measured secondary-path IR, then `estimated_reduction_db` will stay at or above 6 dB for a 1050 Hz tone, because this is the closest distinct tone to the successful 1000 Hz case.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same connect/prime flow on the phone app

## Variable
- Phone tone frequency set to `1050 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If 1050 Hz does not clear 6 dB, the tone-seeded path-aware version still is not stable enough to count as generalized.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 1050 Hz tone reference
- Control path: `src/noise_canceller.py --mode phone_reference`
- Important parameters:
  - `--phone-server-url http://127.0.0.1:8765`
  - `--tone-secondary-path-ir runs/20260526-090237/secondary_path_ir.npy`
- Commit hash: `f0eb1ee`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode phone_reference \
  --input-device 1 \
  --output-device 2 \
  --phone-server-url http://127.0.0.1:8765 \
  --tone-secondary-path-ir runs/20260526-090237/secondary_path_ir.npy
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Start the reference controller first so it waits on the phone server.
4. Start the phone tone runner with 1050 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The controller may be too specific to exactly 1000 Hz and lose enough cancellation just outside that value.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
- Pending

## Decision
- `pending`

## Conclusion
- Pending

## Next Step
- If this clears 6 dB, the current reference path is stable enough to count the 1000 Hz neighborhood as generalized.
- If it fails, the current tuning path is too narrow and needs a broader rethink.

## Notes
- This is the tightest possible generalization check around the existing 1000 Hz success.
- The controller must start first so it can wait for the live `play_tone` command.
