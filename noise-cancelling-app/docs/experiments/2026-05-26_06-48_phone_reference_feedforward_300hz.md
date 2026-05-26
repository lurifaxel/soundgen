# Experiment: phone-reference feedforward at 300 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check whether the phone-server reference feedforward controller also works on a third distinct phone tone in the middle of the range we care about.

## Hypothesis
If the controller waits for the live `play_tone` command and uses the exact phone WAV as its reference signal, then `estimated_reduction_db` will stay at or above 6 dB for a 300 Hz tone, because the controller is driven by the real source waveform rather than a guessed tone model.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same controller mode (`phone_reference`)
- Same connect/prime flow on the phone app

## Variable
- Phone tone frequency set to `300 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the 300 Hz feedforward run does not clear 6 dB, the reference strategy still needs more work before it can be treated as generalized.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 300 Hz tone reference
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
4. Start the phone tone runner with 300 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The controller may not converge as well at this frequency, or the app/server state may not be ready in time.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
- Run dir from the phone runner: `runs/phone_noise_lab/20260526-064819`
- Run dir from the feedforward controller: `runs/20260526-084815`
- `estimated_reduction_db`: `5.41450175495811`
- `before.tone_mag_db`: `50.79364786275411`
- `after.tone_mag_db`: `45.379146107796004`
- `detected_regime`: `narrowband`

## Decision
- `tune`

## Conclusion
- The same feedforward strategy got close at 300 Hz but missed the 6 dB target by a little.
- That suggests the method is still broadly on the right track, but the mid-band case needs either a bit more controller tuning or a better neighboring frequency to count as a solid win.

## Next Step
- Try a nearby third tone that is more likely to clear the threshold cleanly, then come back and decide whether 300 Hz needs tuning or is simply a marginal case.

## Notes
- This is the third generalized check for the reference-source feedforward path.
- The controller must start first so it can wait for the live `play_tone` command.
- 300 Hz was close enough to be informative, but not enough to count toward the final three-sound target yet.
