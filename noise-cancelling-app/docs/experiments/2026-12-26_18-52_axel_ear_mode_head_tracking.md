# Experiment: axel tries ear mode with the camera following the head

## Status
- `done`. 2026-12-26, axel at the main Mac. Read from the saved logs afterwards.

## Purpose
Does ear mode run without stalls with the camera in its own process (PR 195), and does the anti-tone follow the head?

## Method
`live_cancel.py --ears --volume 55`, five head positions, a 150 Hz tone from the other MacBook at volume 60.
Run `runs/live-ears/20261226-185244-113344`.

## Results
- All five positions were measured, both ears, in about 4.5 minutes. No stalls; the run with the camera in the same
  process stalled 5 times.
- At the phone before that, about 28 dB quieter (median of 5 readings).
- The ears took over for about 50 s. No check, so no figure at the ears.
- The camera gave a head position in 40 of 41 log entries and the anti-tone was re-aimed as it moved.
- The anti-tone was off whenever the head was more than 3 cm outside the measured places (leaning back 5 to 13 cm,
  or far to one side), as designed.
- The anti-tone was often at its level limit. The phone was 3 to 5 cm from the ear in most holds, 9 cm in the first.

## Limits
One run, one pitch, no measurement at the ears. That the separate process removed the stalls rests on this one run.

## Decision
`keep` the separate camera process.

## Next Step
Check at the ears with `c` while sitting still in a measured place, and compare with the one-position figure
(10.4 dB left, 6.8 dB right).
