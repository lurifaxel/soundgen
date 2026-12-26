# Experiment: axel calibrates the ears by sweeping the phone

## Status
- `done`. 2026-12-26, axel at the main Mac. Read from the saved logs afterwards.

## Purpose
First real try of `--sweep`: one hold at each ear, then a slow sweep around it, instead of holds at five positions.

## Method
`live_cancel.py --ears --sweep --volume 55`, a 150 Hz tone from the other MacBook at volume 60.
Run `runs/live-ears/20261226-185945-161216`.

## Results
- Both holds and both sweeps (35 readings each) were accepted. About 2.5 minutes from `e` to done.
- Check at the ears: **left 7.2 dB** quieter (rounds 5.9, 9.1), **right 5.9 dB** (4.9, 7.1). The phone was 5.5 and
  6 cm from the ear.
- At the phone before that, 20 dB quieter (median of 7 readings).
- One stall as calibration finished, mended in 10 s.
- The camera followed the head. The anti-tone was off about a third of the time, when the head was more than about
  9 cm from where it was calibrated, as designed.
- The anti-tone was at its level limit almost all the time it was on.
- The first `e` said "no steady tone to cancel" with the tone playing, as in an earlier run; a second `e` worked.

## Limits
One run, one pitch. The one-position run without the camera got 10.4 and 6.8 dB; one run each does not separate
the two methods. That the level limit holds the figures down is a guess.

## Decision
`tune`

## Next Step
Repeat the check at a higher Mac volume (below the limit of 75), or with a quieter source, to see whether the level
limit matters. Find why ear calibration sometimes hears no steady tone right after the phone mode.
