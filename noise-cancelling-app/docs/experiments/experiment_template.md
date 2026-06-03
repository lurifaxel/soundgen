# Experiment: <name>

## Status
- `planned` | `running` | `done` | `failed`
- Start time: YYYY-MM-DD:HH-MM-SS
- End time:   YYYY-MM-DD:HH-MM-SS

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: x min y s
- phase 2: x min y s

## Purpose
What this is trying to learn.

## Hypothesis
If `<change>`, then `<primary metric>` will `<move by amount>`, because `<reason>`.

## Control
What stays the same.

## Variable
What changes in this run.

## Primary Metric
The one number that decides the result.

## Stop Condition
When to stop, rerun, or abandon the idea.

## Setup
- Device(s)
- Signal type
- Control path
- Important parameters
- Source settings: include JBL device, the exact JBL physical/device volume if known, and `--source-amplitude` or equivalent generated source level.
- If the run self-calibrates source visibility, record the calibration sweep amplitudes, the chosen source amplitude, and the calibration report path.
- Anti-noise settings: include Mac output device, the exact Mac system volume, and anti-noise amplitude range. Check and set the Mac volume to a known audible level before starting the run.
- Commit hash
- Hardware check: explicitly verify which machine/device chain is being used (for example Mac vs RPi, and whether the phone/USB/adb path is actually connected) before running.

## Setup Command
Exact deterministic setup command used to prepare the hardware chain before the run, if any.

## Run Command
Exact command used.

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
What failure would mean the idea is wrong.

## Artifacts
- `runs/.../config.json`
- `runs/.../phone_command_log.jsonl`
- `runs/.../mic_recording.wav`
- `runs/.../report.json`
- `runs/.../phone_noise_lab_summary.svg`

## Results
Key numbers and what happened.

## Decision
- `repeat`
- `tune`
- `discard`
- `promote`

## Conclusion
What we learned.

## Next Step
The next experiment or fix.

## Notes
Anything fragile, weird, or worth remembering.
