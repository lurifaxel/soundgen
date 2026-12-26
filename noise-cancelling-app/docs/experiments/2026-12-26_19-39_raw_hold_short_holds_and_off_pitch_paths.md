# Experiment: a 1.5 s hold from raw sound, 3 and 4 reading holds, and probe tones off the noise's pitch

## Status
- `done`. 2026-12-26, real Macs, the phone propped in one spot.

## Purpose
Check on real sound what 19:30 (`how_short_can_a_measurement_be`) predicted.

## Method
Mac volume 55; the other MacBook played 150 Hz at volume 60, except for the paths, measured with it silent.
- `scripts/raw_hold.py`: `runs/raw-hold/20261226-194102`.
- Holds of 3 and 4 readings (0.3 s settle), the clocks' drift taken from a 10-reading hold before them; scored against
  a 24-reading hold, then one 6 s on/off each (`runs/ears-tests/20261226-194111-112281`).
- Each speaker to the phone against the MacBook microphone at 148, 150, 152 and 150 Hz again
  (`runs/ears-tests/20261226-193951-529260`). One common complex factor is fitted out before comparing.

## Results
Raw sound, predicted from slices of one 6 s recording (20% of it unexplained):

| Slice | median dB | worst tenth |
| --- | --- | --- |
| 1.5 s | 24 | 18 |
| 2.8 s | 26 | 24 |
| 4.1 s | 35 | 26 |

| Hold | predicted dB (four holds) | on the air, first of them |
| --- | --- | --- |
| 3 readings | 13.8 to 21.6, median 19.8 | 8.6 |
| 4 readings | 16.9 to 20.5, median 19.3 | 15.4 |
| 24 readings | (reference) | 19.6 |

Paths: 150 Hz twice differs 3%; 148 used for 150 is off 4%, 152 off 2%, their mean 3%.

## Limits
One spot, one pitch, one on/off each. The raw-sound slices are scored against their own recording and were not tried
on the air. The paths were close to the speakers; the common factor at the noise's pitch is not given by this.

## Decision
- 4 readings (about 3 s) is nearly as good as a long hold; 3 is too few.
- Probe tones a couple of hertz off the noise are worth building on, unlike the simulated room suggested.

## Next Step
Play anti-tones from a raw 1.5 s measurement and measure them on the air.
