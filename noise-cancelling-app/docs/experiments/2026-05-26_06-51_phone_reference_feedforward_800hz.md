# Experiment: phone-reference feedforward at 800 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check whether the phone-server reference feedforward controller generalizes to a third tone in the upper-mid range, after the 300 Hz attempt came in borderline and 600 Hz missed.

## Hypothesis
If the controller waits for the live `play_tone` command and uses the exact phone WAV as its reference signal, then `estimated_reduction_db` will stay at or above 6 dB for an 800 Hz tone, because the controller is driven by the real source waveform rather than a guessed tone model.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same controller mode (`phone_reference`)
- Same connect/prime flow on the phone app

## Variable
- Phone tone frequency set to `800 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the 800 Hz feedforward run does not clear 6 dB, the current reference strategy still needs tuning before it can be treated as generalized across three tones.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 800 Hz tone reference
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
4. Start the phone tone runner with 800 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The controller may continue to be strong on some tones but not this one, which would suggest the feedforward profile still needs tuning.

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
- If this clears 6 dB, we have the third sound and can focus on repeatability.
- If it fails, decide whether to tune the controller profile or switch to a better third tone.

## Notes
- This run is the best remaining near-term chance to finish the three-sound objective without adding a new controller architecture.
- The controller must start first so it can wait for the live `play_tone` command.
