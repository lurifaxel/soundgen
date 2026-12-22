# Experiment: phone-reference feedforward at 1000 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `running`

## Purpose
Check whether the phone-server reference feedforward controller generalizes from the earlier 120 Hz win to a clearly different phone tone.

## Hypothesis
If the controller waits for the live `play_tone` command and uses the exact phone WAV as its reference signal, then `estimated_reduction_db` will stay at or above 6 dB for a 1000 Hz tone, because the controller is driven by the real source waveform rather than a guessed tone model.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same controller mode (`phone_reference`)
- Same connect/prime flow on the phone app

## Variable
- Phone tone frequency set to `1000 Hz` instead of `120 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the 1000 Hz feedforward run does not clear 6 dB, do not claim the reference strategy has generalized yet.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 1000 Hz tone reference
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
4. Start the phone tone runner with 1000 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The 1000 Hz reference may still work in the mic but not produce enough reduction to satisfy the threshold, or the phone/app state may not be ready when the controller starts waiting.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
- Run dir from the phone runner: `runs/phone_noise_lab/20260526-064656`
- Run dir from the feedforward controller: `runs/20260526-084652`
- `estimated_reduction_db`: `9.025623613646331`
- `before.tone_mag_db`: `40.591723351693076`
- `after.tone_mag_db`: `31.566099738046745`
- `detected_regime`: `mixed`

## Decision
- `promote`

## Conclusion
- The phone-reference feedforward path generalized to a very different second tone and stayed above the 6 dB target.
- That is evidence the strategy is not limited to the earlier 120 Hz case.

## Next Step
- Move to a third distinct phone sound to check whether the same controller strategy keeps adapting without being specifically configured per tone.
- If needed, repeat the 1000 Hz run once for repeatability before moving on.

## Notes
- This is the first generalization check after the 120 Hz feedforward win.
- The controller must start first so it can wait for the live `play_tone` command.
- The app/device state was correct during the run, and the phone-reference controller still converged cleanly.
