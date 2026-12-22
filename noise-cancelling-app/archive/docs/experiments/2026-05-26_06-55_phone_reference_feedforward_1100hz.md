# Experiment: phone-reference feedforward at 1100 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check whether the same phone-server reference feedforward controller still works just above the 1000 Hz tone that already succeeded.

## Hypothesis
If the controller waits for the live `play_tone` command and uses the exact phone WAV as its reference signal, then `estimated_reduction_db` will stay at or above 6 dB for an 1100 Hz tone, because the controller is already strong in the 1000 Hz neighborhood and should not need special casing for a nearby tone.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same controller mode (`phone_reference`)
- Same connect/prime flow on the phone app

## Variable
- Phone tone frequency set to `1100 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the 1100 Hz feedforward run does not clear 6 dB, the current strategy is not stable enough around the successful 1000 Hz case.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 1100 Hz tone reference
- Control path: `src/noise_canceller.py --mode phone_reference`
- Important parameters: `--phone-server-url http://127.0.0.1:8765`
- Commit hash: `f0eb1ee`

## Run Command
```bash
.venv/bin/python src/noise_canceller.py \
  --mode phone_reference \
  --input-device 1 \
  --output-device 2 \
  --phone-server-url http://127.0.0.1:8765
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Start the reference controller first so it waits on the phone server.
4. Start the phone tone runner with 1100 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The current algorithm may only be strong at the exact 1000 Hz setting and lose enough cancellation a little above that.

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
- If this clears 6 dB, the current phone-reference feedforward path is working across three distinct tones.
- If it fails, decide whether to tune the controller or switch back to a more deliberately different third sound.

## Notes
- This is the least disruptive next test after the 1000 Hz success.
- The controller must start first so it can wait for the live `play_tone` command.
