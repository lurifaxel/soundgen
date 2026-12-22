# Experiment: tone-seeded phone-reference feedforward at 200 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check whether the current tone-seeded, path-aware phone-reference controller still works on a second low-frequency tone near the already successful 120 Hz case.

## Hypothesis
If the controller waits for the live `play_tone` command, uses the exact phone WAV as its reference signal, and applies the measured secondary-path IR, then `estimated_reduction_db` will stay at or above 6 dB for a 200 Hz tone, because this is the closest remaining distinct sound to the low-frequency case that already works.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same connect/prime flow on the phone app

## Variable
- Phone tone frequency set to `200 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If 200 Hz does not clear 6 dB, the current algorithm still does not cover a second low-frequency tone.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 200 Hz tone reference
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
4. Start the phone tone runner with 200 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The controller may still only be reliable on the exact 120 Hz case, which would mean the frequency window is narrower than hoped.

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
- If this clears 6 dB, we have the low-frequency second sound and only need one more distinct sound.
- If it fails, the controller still needs a broader redesign.

## Notes
- This is the most conservative third-tone candidate left after the high-frequency cases missed the target.
- The controller must start first so it can wait for the live `play_tone` command.
