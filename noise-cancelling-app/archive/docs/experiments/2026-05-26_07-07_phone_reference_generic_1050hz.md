# Experiment: generic phone-reference feedforward at 1050 Hz

Filename convention: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC, timestamp first.

## Status
- `failed`

## Purpose
Retry a tone just above the known-good 1000 Hz case using the restored generic phone-reference controller that already produced successful reductions on 120 Hz and 1000 Hz.

## Hypothesis
If the controller waits for the live `play_tone` command and uses the exact phone WAV as its reference signal, then `estimated_reduction_db` will stay at or above 6 dB for a 1050 Hz tone, because this is the nearest distinct tone to the previously successful 1000 Hz case under the restored controller.

## Control
- Same LG_H870 phone
- Same Mac audio path and output device
- Same connect/prime flow on the phone app
- Same restored generic phone-reference controller

## Variable
- Phone tone frequency set to `1050 Hz`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If 1050 Hz does not clear 6 dB, the restored generic controller still appears too narrow to count as generalized.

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
- The restored controller may still be tight around 1000 Hz and lose enough cancellation just above that point.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
- The first pass under the restored controller hit a leftover branch artifact, so the raw result is not usable.

## Decision
- `discard`

## Conclusion
- Superseded by the clean retry in [2026-05-26_07-08_phone_reference_generic_1050hz_retry.md](./2026-05-26_07-08_phone_reference_generic_1050hz_retry.md).

## Next Step
- Use the clean retry note for the actual result.

## Notes
- The previous tone-seeded branch was discarded as a regression.
- This rerun uses the controller version that already succeeded on 120 Hz and 1000 Hz.
