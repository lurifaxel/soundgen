# Experiment: how far can the head move at 150, 300 and 450 Hz? (simulated)

## Status
- `done`. Made-up rooms; no sound. 2026-12-26, about 22:08 UTC.

## Purpose
axel heard the anti-tones by themselves after the buzz run. Would a few centimetres of head movement do that at
300 or 450 Hz?

## Method
`python -m noise_cancelling.simulate_head_distance --frequencies 150 300 450 --cases 60`, the "fixed" column: one
measurement at each ear, live mode's cautious aim, the head moved in a random direction.

## Results
Median dB quieter over both ears (share of rooms where it gets louder).

| Moved | 150 Hz | 300 Hz | 450 Hz |
| --- | --- | --- | --- |
| 0 cm | 16.4 (0%) | 13.6 (0%) | 11.6 (0%) |
| 2 cm | 15.1 (0%) | 12.5 (0%) | 10.8 (0%) |
| 4 cm | 14.4 (0%) | 11.1 (0%) | 9.0 (0%) |
| 6 cm | 13.3 (0%) | 9.8 (0%) | 7.2 (0%) |
| 10 cm | 11.1 (0%) | 7.4 (2%) | 4.4 (3%) |
| 16 cm | 8.8 (7%) | 4.9 (12%) | 2.8 (23%) |

## Conclusion
A few centimetres costs a few dB but does not make it louder. Under 6 dB comes at about 24, 13 and 8 cm. Head
movement up to about 6 cm does not explain anti-tones heard by themselves. Following a steady buzz did not slip in
[the whole-noise simulation](2026-12-26_21-55_ear_mode_on_whole_household_noise.md) either. Not explained.

## Limits
A ball for a head and a made-up room. Nothing about the real speakers, or two ears aimed at once with a poor
measurement (misfit 0.48 in the run).

## Next Step
On the Macs: `c` at each ear, and the saved takes (`take-*.npz`) if a reading fits poorly again.
