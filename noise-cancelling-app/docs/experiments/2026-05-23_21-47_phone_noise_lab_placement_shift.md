# Experiment: Phone noise lab placement shift

## Status
- `done`

## Purpose
See how much the measured phone tone changes when the phone position changes, using the same short 120 Hz test.

## Hypothesis
Moving the phone changes how strongly and how consistently the Mac mic hears the tone.

## Setup
- Phone: Android dev build of `mobile/phone-noise-source`
- Mac: Python measurement runner
- Control path: `adb reverse tcp:8765 tcp:8765`
- Default URL: `http://127.0.0.1:8765`
- Signal: `120 Hz` tone
- Run mode: `--quick`
- Baseline placement: phone about `15 cm` to the right and `15 cm` behind the Mac
- Moved placement: phone about `15 cm` to the right of the Mac, but not behind it

## Procedure
1. Move the phone to a new position.
2. Run the same quick 120 Hz measurement.
3. Compare the new mic response to the earlier baseline.

## Success Criteria
- The run completes.
- The artifacts are written.
- The tone metric changes enough to show the placement mattered.

## Artifacts
- `runs/phone_noise_lab_move_120/<timestamp>/config.json`
- `runs/phone_noise_lab_move_120/<timestamp>/phone_command_log.jsonl`
- `runs/phone_noise_lab_move_120/<timestamp>/mic_recording.wav`
- `runs/phone_noise_lab_move_120/<timestamp>/run_manifest.json`
- `runs/phone_noise_lab_move_120/<timestamp>/report.json`
- `runs/phone_noise_lab_move_120/<timestamp>/phone_noise_lab_summary.svg`

## Results
- `runs/phone_noise_lab_move_120/20260523-214742`
- `tone_mag_delta_db`: `43.22239717633917`
- `wideband_delta_db`: `6.5502616923074015`

Compared with the earlier `120 Hz` quick baseline from the original position, the moved position produced a stronger tone response at the mic. That means the physical placement mattered a lot.

## Conclusion
The setup is sensitive to phone placement, and the moved phone position gave a stronger measurable tone in this room.

## Next Step
Try a quick amplitude sweep at the better position to see whether the signal scales cleanly or just gets louder and messier.

## Notes
This is still a measurement-only test. We are not attempting cancellation yet.
