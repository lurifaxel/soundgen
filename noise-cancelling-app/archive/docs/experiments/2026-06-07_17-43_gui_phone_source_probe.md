# Experiment: GUI phone source probe

## Status
- `done`
- Start time: 2026-06-07_17-43-00Z
- End time: 2026-06-07_17-43-00Z

## Purpose
Add a GUI action that picks an output device, sends a short tone, and reports the phone-side dB delta.

## Hypothesis
If the GUI wraps the existing phone source visibility script, then the phone-side tone delta can be measured from one bounded action without a manual shell command.

## Control
Existing GUI device routing and phone-preflight behavior stay the same.

## Variable
New phone source probe card, output device selector, and short tone probe defaults.

## Primary Metric
Phone-side tone delta in dB from the probe report.

## Stop Condition
Stop when the GUI can launch the probe and show the report summary.

## Setup
- Device(s): Mac GUI, phone app, and any visible output device such as JBL Flip 5 or MacBook Pro Speakers.
- Signal type: short single-tone probe.
- Control path: phone source visibility script.
- Important parameters: quick warmup, short measure window, single selected output device.
- Source settings: selected output device and probe amplitude from the GUI.
- Anti-noise settings: not used.
- Hardware check: phone preflight and phone microphone meter must be ready before the probe starts.

## Setup Command
The GUI now prepares the phone demo before launching the source probe.

## Run Command
Use the new "Phone source probe" card in the GUI.

## Procedure
1. Pick an output device in the new probe card.
2. Set the probe frequency and amplitude.
3. Start the probe.
4. Read the phone-side dB delta from the report summary.

## Expected Failure Mode
The phone app is not on the expected screen, or the chosen output device is not visible to PortAudio.

## Artifacts
- `runs/phone_source_visibility_gui/.../config.json`
- `runs/phone_source_visibility_gui/.../phone_mic_samples.jsonl`
- `runs/phone_source_visibility_gui/.../report.json`

## Results
The GUI now includes a dedicated phone source probe card.

## Decision
- `promote`

## Conclusion
The GUI can now launch a short phone-side source probe without a shell command.

## Next Step
Use the probe card to compare JBL Flip 5 and MacBook Pro Speakers on the current geometry.
