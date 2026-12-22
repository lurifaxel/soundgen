# Experiment: Mac tone sanity check

## Status
- `done`
- Start time: 2026-06-03:06-25-00
- End time: 2026-06-03:06-26-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: pending
- tone run: pending
- review and writeup: pending

## Purpose
Verify that the MacBook speaker path can still make a clear audible tone on its own, separate from any phone or JBL quiet-spot setup.

## Hypothesis
If the Mac output path is working, then a short `1000 Hz` tone run on the MacBook speakers will be clearly audible and the run report will show the tone path completed without errors.

## Control
Mac audio device selection, current system state, and the direct tone-mode command path.

## Variable
Tone frequency and run duration.

## Primary Metric
Whether the Mac tone run completes and produces an audible tone on the MacBook speakers.

## Stop Condition
Stop after one short sanity run unless the output is suspiciously silent or the command fails.

## Setup
- Device(s): MacBook Pro speakers and MacBook Pro microphone
- Signal type: single sine tone
- Control path: local `noise_canceller.py` tone mode
- Important parameters: `--freq 1000`, short duration, Mac output device `2`
- Source settings: direct Mac tone generation, not the JBL source
- Anti-noise settings: not used in a quiet-spot sense; this is just a Mac output sanity check
- Commit hash: current working tree before this run
- Hardware check: confirm the Mac output device is visible before running

## Run Command
`./.venv/bin/python src/noise_canceller.py --mode tone --input-device 1 --output-device 2 --freq 1000 --duration 3 --sample-rate 48000 --tone-amp 0.2 --output-dir runs/mac_tone_sanity_check`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The Mac output path is not active, the tone is inaudible, or the tone command fails before audio starts.

## Artifacts
- `runs/.../report.json`
- `runs/.../mic_recording.wav`
- `runs/.../speaker_output.wav`

## Results
The Mac tone run completed successfully and the speaker path produced a measurable `1000 Hz` signal at the microphone.

Key values from `runs/mac_tone_sanity_check/20260603-082629/report.json`:
- `tone_mag_db` before: `-34.56 dB`
- `tone_mag_db` after: `-25.75 dB`
- `estimated_reduction_db`: `-8.81 dB`
- The negative reduction here is expected for the tone-mode sanity check because the point was to make the Mac output path clearly active, not to cancel anything.

## Decision
- `promote`

## Conclusion
The MacBook speaker path is alive and can generate a clear tone. For this setup, the important fact is that the `1000 Hz` tone reached the mic strongly enough to change the measured tone bin by almost `9 dB`.

## Next Step
Use this as the Mac-output sanity check before any further authority or quiet-spot experiments.

## Notes
This is a pure Mac output diagnostic, not a cancellation experiment.
