# 180 Hz predictive live 5 s hold validation

## Purpose
Check whether the stronger calibrated predictive hold is now audible and usable in the room.

## Hypothesis
The stronger gain, segmented hold, and anti-floor clamp will keep the anti-noise loud enough to matter.

## Setup
- Keep the current JBL geometry fixed.
- Use the current predictive 180 Hz wrapper.
- Keep the health-calibrated anti floor, segmented hold, and relaxed confidence gate.

## Procedure
- Run the predictive 180 Hz live hold once.
- Score the result against the paired control window.

## Success Criteria
- The live 5 s hold shows usable positive reduction.
- The anti-noise is audibly present and not obviously frozen.

## Artifacts
- No successful run artifacts were produced.
- The wrapper failed before the predictive experiment started.

## Results
- The run failed during device resolution.
- Available output devices were `BlackHole 2ch`, `MacBook Pro Speakers`, `Microsoft Teams Audio`, and `NoMachine Audio Adapter`.
- `JBL Flip 5` was not visible to `sounddevice`.

## Conclusion
- The live 5 s hold could not be executed.
- Device visibility is the current blocker.

## Next Step
- Reconnect or expose the JBL speaker to PortAudio, then rerun the same 5 s hold.
