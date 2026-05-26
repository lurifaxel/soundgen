# Experiment: tone-seeded phone-reference feedforward at 1100 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Rerun the 1100 Hz case under the new tone-seeded, path-aware phone-reference controller using the freshly measured secondary-path IR to see whether the algorithmic change fixes the earlier failure.

## Hypothesis
If the controller waits for the live `play_tone` command, uses the exact phone WAV as its reference signal, seeds the tone controller from that waveform, and applies the measured secondary-path IR, then `estimated_reduction_db` will stay at or above 6 dB for 1100 Hz, because the controller now has both the right source waveform and a better model of the acoustic path.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same connect/prime flow on the phone app

## Variable
- Tone-seeded, path-aware phone-reference controller behavior

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If this rerun still misses 6 dB, the current line of tuning is not enough and a larger controller redesign is needed.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 1100 Hz tone reference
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
4. Start the phone tone runner with 1100 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The secondary-path IR may still be too stale or inaccurate to fully fix the phase error at this frequency.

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
- If this clears 6 dB, the new phone-reference controller is a real generalized path.
- If it fails, use the same setup to test a nearby frequency or revisit the controller architecture.

## Notes
- This is the most informative remaining test because it checks both the tone-seeded logic and the measured acoustic path together.
- The controller must start first so it can wait for the live `play_tone` command.
