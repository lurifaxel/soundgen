# Experiment: do the ear markers sit on the ears?

## Status
- `done`, once, judged by eye.
- Start time: 2026-12-24:10-41 UTC
- End time:   18 s later

Written after the run, from the review of the recording that day.

## Purpose
The first look at ear tracking on a real face.

## Hypothesis
None was written down. The question was whether the markers look to be on the ears.

## Control
One person, one Mac.

## Variable
The person turned and tilted their head.

## Primary Metric
Distance from marker to ear canal, by eye.

## Stop Condition
One recording.

## Setup
- Device(s): MacBook camera. No sound and no phone.
- Control path: the camera check with `--debug`, screen recorded.
- Commit hash: not recorded.
- Hardware check: the recording shows the real camera picture.

## Setup Command
None.

## Run Command
The camera check with `--debug`; the exact command line was not recorded.

## Procedure
Record the debug page while moving the head, then look at the frames.

## Expected Failure Mode
Markers on the wrong side, or not following the head.

## Artifacts
An 18 s screen recording, kept on the Mac and not added to the repo.

## Results
All of these are estimates by eye, about 1 cm either way.

- Left and right were not swapped, and the markers followed the head through turns and tilts.
- With the head turned and the ear in view, the marker sat about 1.5 cm in front of the ear canal and
  a little high, on both sides.
- Facing the screen, both markers sat about 1 cm inside the ears.
- For about 4 of the 18 s (very close, turned far or partly out of frame) no face was found or the
  reading was rejected.
- The text drawn over the picture was hard to read.

## Decision
- `tune`: where `see/face.py` takes the ears to be.

## Conclusion
The tracking follows a real face. It has since had its ear positions set from published head
measurements, which agree with this recording to within about 0.5 cm. No new recording was made.

## Next Step
Run the [ruler check](2026-12-23_07-35_ruler_check.md) in its present form, and look at the markers again.

## Notes
A recording cannot show whether the distances in cm are right.
