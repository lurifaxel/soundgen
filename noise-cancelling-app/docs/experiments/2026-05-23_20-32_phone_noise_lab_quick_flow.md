# Experiment: Phone noise lab quick flow

## Status
- `done`

## Purpose
Verify the new phone-source to Mac measurement loop works end to end with a short, low-friction run.

## Hypothesis
A short USB-reverse run is enough to confirm the app, control server, phone playback, and Mac mic capture all work together.

## Setup
- Phone: Android dev build of `mobile/phone-noise-source`
- Mac: Python measurement runner
- Control path: `adb reverse tcp:8765 tcp:8765`
- Default URL: `http://127.0.0.1:8765`
- Signal: 120 Hz tone
- Run mode: `--quick`

## Procedure
1. Start the Mac measurement runner.
2. Run `adb reverse tcp:8765 tcp:8765`.
3. Open the phone app and connect.
4. Tap `Prime audio`.
5. Let the Mac trigger the tone and finish the run.

## Success Criteria
- Phone connects to the Mac server.
- Phone plays the tone.
- Mac records the mic.
- Artifacts are written.

## Artifacts
- `runs/phone_noise_lab/<timestamp>/config.json`
- `runs/phone_noise_lab/<timestamp>/phone_command_log.jsonl`
- `runs/phone_noise_lab/<timestamp>/mic_recording.wav`
- `runs/phone_noise_lab/<timestamp>/run_manifest.json`
- `runs/phone_noise_lab/<timestamp>/report.json`
- `runs/phone_noise_lab/<timestamp>/phone_noise_lab_summary.svg`

## Results
The flow worked end to end over USB reverse, and the quick preset made the run short enough to use interactively.

## Conclusion
The basic experiment loop is usable.

## Next Step
Run the same flow with different frequencies and amplitudes, then decide where longer runs are needed.

## Notes
USB reverse is the reliable path for the current setup. Wi-Fi mode is still useful later, but not required for quick experiments.
