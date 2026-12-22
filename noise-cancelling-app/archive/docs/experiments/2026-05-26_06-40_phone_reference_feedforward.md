# Experiment: phone-server reference feedforward cancellation

## Status
- `done`

## Purpose
Use the phone noise lab server's actual `play_tone` WAV as the reference signal for cancellation instead of trying to infer the tone from the mic.

## Hypothesis
If the controller waits for the phone server to publish the active `play_tone` command and uses that exact WAV as the reference signal, then it will reduce the tone by at least 6 dB, because the anti-noise will be driven by the real source waveform rather than a guessed dominant frequency.

## Control
- Same device pair, same placement, same phone source, same output routing.
- Same Mac audio path, only the reference source changes.

## Variable
- Use the phone server's active `play_tone` audio file as the controller reference.

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the feedforward reference does not produce at least 6 dB reduction, discard this reference-source strategy or retune it.

## Setup
- Device(s): LG_H870 phone source + Mac audio path
- Signal type: phone-generated tone reference
- Control path: `src/noise_canceller.py --mode phone_reference`
- Important parameters: `--phone-server-url http://127.0.0.1:8765`
- Commit hash: `da9c8ad`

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
4. Start the phone tone runner with the same tone settings.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The controller misses the command timing, or the reference playback is not aligned enough with the mic path to produce a reduction.

## Artifacts
- `runs/.../report.json`
- `runs/.../mic_recording.wav`
- `runs/.../speaker_output.wav`
- `runs/.../tone_summary.svg`

## Results
- Run dir from the phone runner: `runs/phone_noise_lab/20260526-064424`
- Run dir from the feedforward controller: `runs/20260526-084408`
- `estimated_reduction_db`: `7.063182346131029`
- `before.tone_mag_db`: `51.16215362784366`
- `after.tone_mag_db`: `44.09897128171263`
- `detected_regime`: `narrowband`

## Decision
- `promote`

## Conclusion
- The feedforward path worked once the controller waited for the live phone-server `play_tone` command and used the exact WAV as its reference.
- This crossed the 6 dB target on the first successful run, so the reference-source strategy is worth keeping.

## Next Step
- Repeat the same feedforward run once to check repeatability.
- If it stays above 6 dB, try the same reference path on a second tone or a different phone placement.

## Notes
- This is the first real feedforward attempt using the phone source as a known reference instead of a blind mic-only lock.
- The controller has to start first so it can wait for the live `play_tone` command instead of missing it.
