# Experiment: the slider that starts at the likeliest spot

## Status
- `done`. 2026-12-27, tone 15:02:45 to 15:07:38 UTC. Read from the saved logs.

## Purpose
After [the first try](2026-12-27_14-45_first_slider_try.md) took too long: does starting at the likeliest spot, with a
narrow range and two slides, make it quicker without losing quiet?

## Method
150 Hz from the other Mac at volume 60, main Mac at 70, main at ea624a5, `quiet.py --first-time`, "No phone? Do it by
ear". Run `runs/user/20261227-150512-201730`. An earlier start had skipped the screen with that button, because the
phone was still connected.

## Results
| | Seconds | Ended at, against the Mac's own null |
| --- | --- | --- |
| start | | +8 dB, +45 degrees |
| timing, narrow range (±45 degrees) | 68 | gave up: pressed "Search wider" |
| timing, all the way round | 22 | +8 dB, +24 degrees |
| strength | 20 | +5.5 dB, +24 degrees |

- About 110 s from "no phone" to done. The first try took about 2.5 minutes.
- In the narrow range the slider went from end to end many times (15 changes of direction) before "Search wider".
  The timing chosen afterwards, +24 degrees, was inside the narrow range.
- Level as the first try (+5.5 against +5 dB). Timing 20 degrees earlier (+24 against +43 to +46).
- No stalls or safety stops.

## Limits
No microphone at the ears, and nothing said yet about how quiet it sounded or how the range felt.

## Decision
`tune`

## Next Step
Ask why the narrow range did not feel enough. Likely the listener cannot tell that the best is inside it without
hearing what lies beyond.
