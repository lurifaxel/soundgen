# Experiment: why the gliding tone lost its drop

## Status
- `done` (the real Mac's log `drift-and-start-20261228-0940.zip`, and a replay on the made-up Mac). The change has not
  run on a Mac.
- Start time: 2026-12-28 09:47 UTC. End time: 10:20 UTC.

## The real run
120.0 to 120.2 Hz over 60 s read 2.8, 0.5, 3.7, 5.9, 8.0 and 11.6 dB at the phone, every 10 s.

- The soft speaker check left a doubt of 0.17, above the 0.05 at which the path is corrected while fading in. So the hum
  was held from 6 to 15 s at 120.033 Hz while it rose past 120.05.
- The correction read that drift as the speakers and turned the path 19 degrees.
- Following then started 0.04 Hz behind. No half-second reading may move the pitch more than 0.003 Hz, which left
  0.0013 Hz a second to catch up with. The timing of the anti-tone, worked out from the log against the glide, trailed
  by about 100 degrees at 20 s, 50 at 30 s, 40 at 40 s and 20 at 50 s (the exact figures depend on when the tone began,
  known to about a second).

The pitch read off at whole seconds looked close late in the run; the timing was what lagged.

## Replay
`glide`: the made-up Mac with the real 0.94 s delay, the same glide, the saved setting, a little other sound. The
figure is what a spot would read where the saved setting is exact, so a steady tone gives about 10.

| | median from 14 s | least |
| --- | --- | --- |
| held and corrected, as in the real run | 1.5 | -1.7 |
| no hold, pitch as before | 7.8 | 6.9 |
| no hold, pitch gain 0.6, step 0.01 Hz, half of each reading taken in while playing | 9.8 | 9.5 |
| the same, three times as fast a glide (before: -1.9) | 9.2 | 8.8 |

Other drifts, error at the made-up ears (before, after): timing swinging 30 degrees -16, -17; 90 degrees -6, -15. A
path wrong before the run reads the same as before without the correction (30% weak -8, 29 degrees -6, 52 degrees 0).

## Changes
- A speaker check that passed is never held or corrected. A whole speaker test is, only if its doubt is above 0.15
  (real ones: 0.03 to 0.13), and after a stall as before.
- The pitch follows faster (`PITCH_GAIN` 0.15 to 0.6, at most 0.01 Hz a reading), and while playing half of each
  reading is taken in, not a quarter.

## What gets no better
The rehearsal with the Mac moved mid-run fails as before (0 dB, silent on and off), and now reports once that the hum
seemed to grow. With the correction no longer run after a check, a badly wrong saved path is not repaired while playing.
