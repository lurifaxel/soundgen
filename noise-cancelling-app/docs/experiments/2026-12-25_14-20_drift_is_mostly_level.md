# Experiment: does the ear/Mac ratio drift in level or in phase? (saved recordings)

## Status
- `done`. Analysis of saved recordings on the Mac; no sound played, nothing recorded.
- Start time: 2026-12-25:14-19 UTC
- End time: 2026-12-25:14-20 UTC (note written afterwards)

## Purpose
Decide whether the phone on a shoulder should correct only the level of the aim or also its phase
([simulation](2026-12-25_14-19_phone_spot_rules_simulated.md)).

## Method
Phone/Mac ratio of the noise in speaker-off readings, -12.4 ppm clock taken out, over long stretches where the
phone lay at one spot ("still" is inferred from how the run was set up, not measured).

## Results
Median (90th percentile) change with the phone still:

| Stretch | after | level | phase |
|---|---|---|---|
| 094159, 200 Hz (tone from the Mac, probably), 856 s | 1 / 5 / 10 min | 8 (17) / 9 (21) / 10 (21) % | 3 (7) / 3 (8) / 4 (9) deg |
| 101452, 400 Hz, ~800 s | 1 / 5 / 10 min | 6 (18) / 8 (19) / 10 (21) % | 2 (20) / 9 (29) / 19 (24) deg |

Readings 10% or more off in level (up to 22%) had a median phase of 2 and 10 deg (worst 25). The long-lag phase at
400 Hz is within what the clock's uncertainty explains. With the phone moved, both changed a lot (position).

## Conclusion
Mostly level, phase small. Moderately sure: two long still stretches, one day. `PhoneSpot` now uses the level of
the share only, which in the simulation is as good under drift and steadier against the clock.
