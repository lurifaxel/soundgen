# Experiment: phone-reference feedforward at 1100 Hz with settle gate

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Rerun the 1100 Hz test after changing the phone-reference controller so it stays muted during the settle window and has time to adapt before anti-tone begins.

## Hypothesis
If the controller waits for the live `play_tone` command, uses the exact phone WAV as its reference signal, and holds anti-tone off through the settle window before turning it on, then `estimated_reduction_db` will stay at or above 6 dB for 1100 Hz, because the controller now has a chance to adapt before it starts cancelling.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same controller mode (`phone_reference`)
- Same connect/prime flow on the phone app

## Variable
- The settle-gated phone-reference controller behavior

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the settle-gated rerun still misses 6 dB, the current approach needs a deeper algorithm change instead of just timing fixes.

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
- The controller may still be too frequency-sensitive even with the settle window, or the phone/server state may not be fresh enough.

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
- If this clears 6 dB, the current phone-reference path is good enough to count as generalized.
- If it fails, inspect whether the improvement was only about timing or whether a new controller architecture is required.

## Notes
- This is the cleanest way to isolate the effect of the settle gate from the earlier failure.
- The controller must start first so it can wait for the live `play_tone` command.
