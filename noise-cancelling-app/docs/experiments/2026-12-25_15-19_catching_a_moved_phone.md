# Experiment: can the app tell that the phone on the shoulder moved? (simulated)

## Status
- `done`. Made-up room; no sound.
- Start time: 2026-12-25:14-52 UTC
- End time: 2026-12-25:15-19 UTC (note written afterwards)

## Purpose
The [rehearsal](2026-12-25_14-45_next_session_rehearsed.md) found a bumped phone costing up to 7 dB unnoticed.

## Method
The rehearsal harness at 100 Hz, the phone moved 2-40 cm after 40 s of listening, and the earlier made-up bump
(speaker path 35% off). Then `simulate_phone_spot`, 40 rooms, 100 and 200 Hz. Motion sensors: the phone app has
no sensor package, and adding one needs a native rebuild that cannot be checked here.

## Results
The angle of the phone's share moves with the phone (10 cm: 0.15 rad, 20 cm: 0.35, 40 cm: 0.6) and hardly with a
drifting noise (under 0.07 rad in the rehearsal; real still-phone drift had a
[median phase of 2-10 deg](2026-12-25_14-20_drift_is_mostly_level.md), worst 25).

dB at the ears, 60-130 s, Mac alone about 26-28: with the limit on the angle at 1.0 rad, then 0.3 rad.

| phone moved | 1.0 rad | 0.3 rad |
|---|---|---|
| 5 cm | 25.3 | 25.3 |
| 10 cm | 21.9 | 21.9 |
| 20 cm | 19.6 | 29.8 |
| 40 cm | 21.0 | 29.9 |
| made-up bump | 19.1 | 24.1 |

With drifting noise nothing changed (18.3 and 18.0 dB at the saved hum), and the phone study keeps its gains.

## Conclusion
`MOST_TURNED` is now 0.3 rad. It catches moves of about 20 cm and more. Moves of 10 cm or less are not caught,
and cost up to 6 dB from about 28 in the made-up room. A real drift that turns more than 17 degrees also sends
the Mac back to working alone, which loses the gain for that while, no more.

## Next step
A live run.
