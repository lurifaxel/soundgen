# Experiment: Speaker probe volume model

## Status
- `done`
- Start time: 2026-06-07_19-09-00Z
- End time: 2026-06-07_19-09-00Z

## Purpose
Document the loudness controls used by the GUI speaker probe and check whether JBL exposes a separate software volume.

## Hypothesis
If the probe uses a digital tone amplitude control and the Mac system output volume, then the GUI can steer loudness without a JBL-specific volume API.

## Control
Keep the current GUI probe card, phone heartbeat path, and selected output device routing.

## Variable
Investigate the available software volume controls for the Mac and JBL speaker path.

## Primary Metric
Whether the selected speaker path exposes a usable software volume setting.

## Stop Condition
Stop when the available loudness controls are identified and documented.

## Setup
- Device(s): Mac GUI, Mac system audio, JBL Flip 5, Android phone mic.
- Signal type: short probe tone from the selected output device.
- Control path: `scripts/run_phone_source_visibility.py`.
- Important parameters: `Tone volume`, `Mac output volume`, warmup window, measure window.
- Source settings: tone amplitude from the GUI plus system output volume.
- Anti-noise settings: not used.
- Hardware check: `SwitchAudioSource` can list JBL Flip 5 as an output device.

## Setup Command
`SwitchAudioSource -a -f json -t output`
`osascript -e 'get volume settings'`

## Run Command
Use the GUI speaker source probe card.

## Procedure
1. Inspect the GUI controls.
2. Check the available output-device listing.
3. Check the macOS output volume CLI.
4. Record whether JBL has its own software volume control.

## Expected Failure Mode
The JBL speaker exposes no separate software volume; only tone amplitude and Mac output volume are available.

## Artifacts
- `README.md`
- `docs/experiments/lessons.md`

## Results
- `SwitchAudioSource` can list the JBL Flip 5 as an output device and can mute or unmute output.
- `SwitchAudioSource` does not expose a JBL-specific volume control.
- `osascript` reports a global macOS output volume, not a JBL-device volume.
- The probe therefore has two software loudness controls: tone amplitude and Mac output volume.

## Decision
- `promote`

## Conclusion
The current toolchain does not provide a separate JBL software volume control.

## Next Step
Use tone amplitude for digital level and Mac output volume for loudness. Treat any JBL knob as manual hardware state.

