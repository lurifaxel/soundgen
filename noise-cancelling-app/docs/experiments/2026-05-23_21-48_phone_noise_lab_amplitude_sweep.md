# Experiment: Phone noise lab amplitude sweep

## Status
- `done`

## Purpose
See how the measured tone changes when we change only the phone tone amplitude at the better placement.

## Hypothesis
There is a usable amplitude range where the tone gets stronger without becoming much noisier or less stable.

## Setup
- Phone: Android dev build of `mobile/phone-noise-source`
- Mac: Python measurement runner
- Control path: `adb reverse tcp:8765 tcp:8765`
- Default URL: `http://127.0.0.1:8765`
- Signal: `120 Hz` tone
- Run mode: `--quick`
- Amplitudes: low, medium, high
- Physical placement: phone about `15 cm` to the right of the Mac, but not behind it

## Procedure
1. Keep the phone and Mac placement fixed.
2. Run the same quick 120 Hz measurement at a few amplitudes.
3. Compare the tone metric and the wideband metric.

## Success Criteria
- Each run completes.
- The artifacts are written.
- The metric scales in a useful way with amplitude.

## Artifacts
- `runs/phone_noise_lab_amp_<amp>/<timestamp>/config.json`
- `runs/phone_noise_lab_amp_<amp>/<timestamp>/phone_command_log.jsonl`
- `runs/phone_noise_lab_amp_<amp>/<timestamp>/mic_recording.wav`
- `runs/phone_noise_lab_amp_<amp>/<timestamp>/run_manifest.json`
- `runs/phone_noise_lab_amp_<amp>/<timestamp>/report.json`
- `runs/phone_noise_lab_amp_<amp>/<timestamp>/phone_noise_lab_summary.svg`

## Results
- `0.1 amplitude`:
  - `runs/phone_noise_lab_amp_010/20260523-214844`
  - `tone_mag_delta_db`: `22.98878446325249`
  - `wideband_delta_db`: `-2.8049990864263634`
- `0.2 amplitude`:
  - `runs/phone_noise_lab_amp_020/20260523-214901`
  - `tone_mag_delta_db`: `41.81371704255156`
  - `wideband_delta_db`: `13.249036131069346`

The stronger amplitude produced a much stronger tone metric in this placement, and it also raised the wideband energy instead of staying neatly isolated.

## Conclusion
`0.2` is a better signal for this setup if the goal is easier measurement, but it is also messier than `0.1`. That makes it a practical default for now, not a proof of cancellation quality.

## Next Step
Use `0.2` as the default for short measurements, then later check whether longer runs change the picture or just confirm it.

## Notes
This is still only a measurement experiment. No cancellation algorithm is being tuned yet.
