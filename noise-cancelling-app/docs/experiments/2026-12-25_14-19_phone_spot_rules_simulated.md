# Experiment: the built phone-on-shoulder rules, simulated

## Status
- `done`. Simulation only.
- Start time: 2026-12-25:14-12 UTC
- End time: 2026-12-25:14-19 UTC (note written afterwards)

## Purpose
Does the app's `PhoneSpot`, with its fallback rules, keep the gain the
[algorithm study](2026-12-25_13-38_phone_as_a_second_reference_simulated.md) found? Would using only the level of
the phone's share, or a tighter limit on its angle, make it safer against a clock error?

## Method
`simulate_phone_spot` now calls `PhoneSpot` itself. 40 rooms at 100 and 200 Hz; the Mac hearing 30% less at once
or over a minute, or no change; reading delay 0.5 s. Clock leftover in rad/s at 100 Hz (measured:
[at most 0.0012](2026-12-25_14-00_phone_clock_against_the_mac.md)). The variants were a throwaway sweep that
replaced `_trusted_share` (level only) or `MOST_TURNED` (0.25 rad instead of 1.0).

## Results
Median dB quieter, mean of both ears, head still, second minute: Mac alone, then with the phone.

| Hz, drift | clock | Mac | as built | level only | angle < 0.25 |
|---|---|---|---|---|---|
| 100, none | 0.001 | 14.1 | 13.6 | 14.3 | 13.6 |
| 100, 30% at once | 0.001 | 8.5 | 13.0 | 12.8 | 13.0 |
| 100, 30% slowly | 0.001 | 8.3 | 12.8 | 12.7 | 12.8 |
| 200, none | 0.001 | 14.9 | 13.1 | 14.1 | 14.0 |
| 200, 30% at once | 0.001 | 9.3 | 11.1 | 11.0 | 11.1 |
| 200, 30% slowly | 0.001 | 9.2 | 10.9 | 10.6 | 10.9 |
| 200, none | 0.003 | 14.9 | 9.7 | 12.1 | 10.6 |
| 200, 30% slowly | 0.003 | 9.2 | 9.2 | 9.5 | 9.4 |

## Conclusion
- At 100 Hz the built rules keep the gain: about +4.5 dB under drift with the measured clock.
- At 200 Hz the gain under drift is about +2 dB, and without drift it can cost up to 2 dB.
- The fallback rules do not catch a slow clock error early: it shows only as less quiet.
- Level only is steadier against the clock, but the simulated drift is a pure level change, which flatters it.
  Whether the real drift also turns in phase was checked next
  ([mostly level](2026-12-25_14-20_drift_is_mostly_level.md)), and the app now uses the level only.

## Next step
A real run at 100-200 Hz.
