# How much the speakers' paths may differ before the phone is asked for (from axel's app runs)

No new sound. axel's starts in the app at 21:28, 21:44 and 21:46 UTC, on the calibration saved at 21:24.

| start | age | apart | noise at the Mac |
|---|---|---|---|
| 21:28 | 3 min | 0.003 | 0.92 times |
| 21:44 | 20 min | 0.040 | 0.85 times |
| 21:46 | 22 min | 0.030 | 0.92 times |

## What kind of drift

Not level and not delay: one common complex factor takes both out before `apart` is worked out, so they cannot
raise it. What is left is one speaker against the other (something beside the Mac, the lid, the Mac moved) or the
test's own scatter. These runs logged only `apart`, so which it was cannot be told.

## Changed

- The limit is 0.07, not 0.05. A 20 cm slide gave 0.084, and for the ears a 20 cm head movement in simulation at
  150 Hz still left a median 7.6 dB (`2026-12-26_21-20_how_far_the_head_can_move`). So a smaller change at the Mac is
  cheaper to live with than a phone round, and the screen offers "Measure again". This is an argument, not a
  measurement: no run has checked at the ears what a 0.07 start sounds like.
- `saved fits` and `speakers differ` now log `sides`: each speaker's size and turn against the common factor. The
  next drifted start says which speaker, and whether in size or turn.

Not tried with sound.
