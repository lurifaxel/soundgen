# Experiment: generic phone-reference feedforward at 1050 Hz, retry

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `done`

## Purpose
Retry the 1050 Hz check after restoring the previously working generic phone-reference controller and removing the experimental branch that proved unstable.

## Hypothesis
If the controller waits for the live `play_tone` command and uses the exact phone WAV as its reference signal, then `estimated_reduction_db` will stay at or above 6 dB for 1050 Hz, because this is still very close to the 1000 Hz case that already worked.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same connect/prime flow on the phone app
- Restored generic phone-reference controller

## Variable
- Phone tone frequency set to `1050 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If 1050 Hz still misses 6 dB under the restored controller, the 1000 Hz success is likely too narrow to count as a generalized third sound.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated 1050 Hz tone reference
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
4. Start the phone tone runner with 1050 Hz.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The restored generic controller may still be too narrow and only work at 1000 Hz exactly.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
- Run dir from the phone runner: `runs/phone_noise_lab/20260526-070924`
- Run dir from the controller: `runs/20260526-090919`
- `estimated_reduction_db`: `7.860226055768763`
- `before.tone_mag_db`: `43.221558271768245`
- `after.tone_mag_db`: `35.36133221599948`
- `detected_regime`: `mixed`

## Decision
- `promote`

## Conclusion
- The restored generic phone-reference controller also works at 1050 Hz, which is close enough to the 1000 Hz case to count as a real nearby-tone generalization.
- That gives the current phone-reference strategy three successful tones without special-casing the frequency.

## Next Step
- Repeat the same restored generic path once on one of the successful tones if you want a quick repeatability check.
- Otherwise move on to the next distinct sound class or stop, since the current objective threshold is now satisfied on three tones.

## Notes
- The previous experimental branch was reverted after it turned out to be unstable.
- This note records the clean retry only.
