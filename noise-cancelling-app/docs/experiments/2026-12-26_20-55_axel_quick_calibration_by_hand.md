# Experiment: axel tries the quick calibration by hand

## Status
- `done`. 2026-12-26, axel at the main Mac. Read from the saved logs afterwards.

## Purpose
First try by hand of the 2 s per ear calibration, with nothing spoken (PR 216) and Space to switch off and on.

## Method
`live_cancel.py --ears --volume 55`, a 150 Hz tone from the other MacBook at volume 60.
Runs `runs/live-ears/20261226-205122-649203` (stopped after 8 s, nothing measured) and `-205516-000430`.

## Results
Second run; axel said it went well.
- About 11 s per ear, no retries; cancelling 41 s after the start. No stalls.
- Built-in checks: left 38 dB, right 23 dB. No `c`, so no independent figure.
- The ears held about 2 minutes, to the end. Space switched off and on twice.
- One measured place, so the aim did not follow the head. The holds were taken with the head 9.5 cm forward of where
  it was at the start; afterwards it was mostly 3 to 13 cm from that place, once 26 cm. The anti-tones stayed on.
- The left speaker was at its limit for about 45 s, a quarter of all readings.

## Limits
One run, one pitch, no check. Built-in figures have been 10 dB or more above later checks.

## Decision
`keep`

## Next Step
Check with `c`. See whether holding the phone pulls the head forward every time, and if so measure where the head
sits afterwards, or widen with `w`.
