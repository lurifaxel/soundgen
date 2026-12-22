# Experiment: Phone noise lab 3-frequency sweep

## Status
- `done`

## Purpose
See whether the quick phone-to-Mac measurement flow changes meaningfully across a small frequency sweep.

## Hypothesis
One tone frequency may produce a cleaner or more repeatable reduction than the others, even with the same geometry.

## Setup
- Phone: Android dev build of `mobile/phone-noise-source`
- Mac: Python measurement runner
- Control path: `adb reverse tcp:8765 tcp:8765`
- Default URL: `http://127.0.0.1:8765`
- Frequencies: `80 Hz`, `120 Hz`, `200 Hz`
- Run mode: `--quick`
- Physical placement: phone about `15 cm` to the right and `15 cm` behind the Mac

## Procedure
1. Run three quick measurements at the three frequencies.
2. Keep phone and Mac placement fixed.
3. Save each run in a separate output directory.

## Success Criteria
- All three runs complete.
- Each run writes the standard artifacts.
- The summary values differ enough to suggest a real frequency effect.

## Artifacts
- `runs/phone_noise_lab_sweep_<freq>/.../config.json`
- `runs/phone_noise_lab_sweep_<freq>/.../phone_command_log.jsonl`
- `runs/phone_noise_lab_sweep_<freq>/.../mic_recording.wav`
- `runs/phone_noise_lab_sweep_<freq>/.../run_manifest.json`
- `runs/phone_noise_lab_sweep_<freq>/.../report.json`
- `runs/phone_noise_lab_sweep_<freq>/.../phone_noise_lab_summary.svg`

## Results
- `80 Hz`:
  - `runs/phone_noise_lab_sweep_80/20260523-214146`
  - `tone_mag_delta_db`: `11.803573356470372`
  - `wideband_delta_db`: `1.706595774895348`
- `120 Hz`:
  - `runs/phone_noise_lab_sweep_120/20260523-214208`
  - `tone_mag_delta_db`: `31.15458399649168`
  - `wideband_delta_db`: `5.359170179496644`
- `200 Hz`:
  - `runs/phone_noise_lab_sweep_200/20260523-214225`
  - `tone_mag_delta_db`: `61.42115727949974`
  - `wideband_delta_db`: `13.032505596520046`

The quick sweep confirmed the control loop works end to end, and the tone level at the mic varies substantially with frequency in this geometry. This is still a tone-source measurement, not a cancellation win.

## Conclusion
The sweep is useful for comparing setups, but it does not yet tell us which frequency cancels best because we have not added anti-noise into this quick flow.

## Next Step
Use the same quick flow to compare another variable, preferably placement or tone amplitude, before moving to longer runs.

## Notes
If the phone app loses its connection state between runs, restart the app or tap `Connect` again before the next measurement.
