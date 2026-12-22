# Experiment: Android higher-frequency audibility check

## Status
- done

## Purpose
Check whether the LG phone can produce a clearly audible tone when the frequency is moved out of the low end that has been hard to hear by ear.

## Hypothesis
If the tone frequency is raised to `1000 Hz`, then the human audibility of the phone tone will improve from "barely a snap" to "clearly audible," because the LG speaker should reproduce midrange frequencies better than `120 Hz`.

## Control
- Same connected LG phone
- Same app build and UI state
- Same USB reverse setup
- Same phone media volume setting
- Same Mac measurement runner
- Same tone amplitude (`0.2`)
- Same `--listen` human-check flow

## Variable
- Tone frequency (`1000 Hz` instead of `120 Hz`)

## Primary Metric
- Human audibility: clearly audible tone vs. only a snap / not audible

## Stop Condition
- If the tone is still not clearly audible, conclude that the issue is not just low frequency and move to output-path / volume / device-hardware diagnosis.

## Setup
- Device(s): LG_H870 Android phone + Mac
- Signal type: single tone
- Control path: `adb reverse tcp:8765 tcp:8765`
- Important parameters: `--listen`, `--frequency-hz 1000`, `--tone-amplitude 0.2`
- Commit hash: `af4e16d`

## Run Command
```bash
cd /Users/axel/Dev/soundgen/noise-cancelling-app
.venv/bin/python scripts/run_phone_noise_lab_measurement.py \
  --input-device 1 \
  --listen \
  --frequency-hz 1000 \
  --tone-amplitude 0.2
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the smallest meaningful test.
4. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
- The tone is still only a short snap, or still not audible at all.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Run dir: `runs/phone_noise_lab/20260525-200004`

Measured summary:
- `tone_mag_delta_db`: `76.44274375806658`
- `wideband_delta_db`: `10.173040882248024`

Artifacts:
- `runs/phone_noise_lab/20260525-200004/config.json`
- `runs/phone_noise_lab/20260525-200004/phone_command_log.jsonl`
- `runs/phone_noise_lab/20260525-200004/mic_recording.wav`
- `runs/phone_noise_lab/20260525-200004/report.json`
- `runs/phone_noise_lab/20260525-200004/phone_noise_lab_summary.svg`

## Decision
- tune

## Conclusion
The 1000 Hz tone played successfully and showed up clearly in the mic metrics, which is stronger evidence that playback is working than the 120 Hz listen tests. The user still reported that it was not clearly audible by ear, so the next issue is likely output route, loudness, or device hardware rather than basic tone playback.

## Next Step
Diagnose the phone output path or speaker loudness. A targeted next experiment could force the loudspeaker route or use a stronger audible test tone to separate routing from audibility.

## Notes
- The app is currently on the expected `phone-noise-source` screen with `http://127.0.0.1:8765`, `Connect`, and `Audio primed`.
- Rerun requested after the first pass did not sound clearly audible to the human listener.
- The app should now also show `Last sync` and `Last command change` timestamps to make command updates easier to verify.
