# Experiment: do the ear markers sit on the ears?

## Status
- `done`, once, judged by eye. Date: 2026-12-24.

## Purpose
The first look at ear tracking on a real face.

## Method
The camera check with `--debug` on the MacBook, and an 18 s screen recording of the page. One person.
The recording was looked at and not added to the repo.

## Results
All of these are estimates by eye, about 1 cm either way.

- Left and right were not swapped, and the markers followed the head through turns and tilts.
- With the head turned and the ear in view, the marker sat about 1.5 cm in front of the ear canal and
  a little high, on both sides.
- Facing the screen, both markers sat about 1 cm inside the ears.
- For about 4 of the 18 s (very close, turned far or partly out of frame) no face was found or the
  reading was rejected.
- The text drawn over the picture was hard to read.

A recording cannot show whether the distances in cm are right. That is the
[ruler check](2026-12-23_07-35_ruler_check.md).

## Decision
- `tune`: where `see/face.py` takes the ears to be. It has since been set from published head
  measurements, which agree with this recording to within about 0.5 cm. No new recording was made.

## Next Step
Run the ruler check in its present form, and look at the markers again.
