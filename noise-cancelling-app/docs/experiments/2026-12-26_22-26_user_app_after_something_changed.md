# Experiment: the user app on a saved calibration after something had changed

## Status
- `done`. 2026-12-26, at the main Mac. Read from the saved logs afterwards.

## Purpose
axel tries the app again on the saved calibration.

## Method
`Quiet.command`, main at a2b9909, Mac volume 70, 150 Hz from the other MacBook at volume 60.
`runs/user/20261226-222602-747774`.

## Results
- Quiet after 19.9 s (11 to 13 s in the runs before): the first speaker test read "differ" (0.077 apart), a second read
  0.062 and was accepted. The right speaker read 1.16 to 1.2 times its saved level, the noise at the Mac 0.63 times.
- One stall 20 s in, mended by itself in 10 s.
- "Measure again" took about 30 s: built-in left 22, right 26 dB; misfit 0.06 and 0.16.
- The anti-tone never dropped out (51 readings), speakers never at the limit, camera saw the head in 50 of them.
- A second listener also noticed the difference, "maybe reduced by about half", which by ear is about 10 dB. It is not
  known whether that was before or after the new measurement, or at whose ears it was made.

## Limits
No `c` check. The listener's figure is a rough impression.

## Decision
`keep`

## Next Step
Find what changed the speaker test and the level at the Mac, and whether a saved calibration this far off should be
reused.
