# Experiment: live run at both ears on a tone from another device

## Status
- `done`. Written afterwards, from the saved results.
- Start time: 2026-12-25:10-35 UTC
- End time: 2026-12-25:10-42 UTC

## Purpose
Milestone 1: 6 dB quieter at both ears on a noise the Mac does not make.

## Hypothesis
What worked at one spot (7.6 to 13 dB) also works at two ears.

## Control
Anti-tones off at the same ear.

## Variable
Ear: left and right.

## Primary Metric
dB quieter at each ear.

## Stop Condition
The end of the guided run.

## Setup
A second phone playing 400 Hz, MacBook speakers, the phone held at each ear, volume 40, code `02a0d20`.
Room "guestroom gynnersäs", source "mac 2". Session `20261225-103541-145614`.

## Run Command
`python3 scripts/live_run.py`

## Results
| Ear | dB | Phone off, on | Share of the speaker cap |
| --- | --- | --- | --- |
| Left | 3.8 (readings 11.0, 1.5, 3.4) | 2.2e-4, 1.4e-4 | 0.95 |
| Right | 3.5 | 8.0e-4, 5.3e-4 | 0.95 |

No tone was found on the first try. The speakers were 20% different at another level. The sound stalled
once in the speaker test and three times while cancelling. The noise at the Mac varied 39% in the holds.
Forecast: at most 1 dB left, 12 dB right.

## Decision
- `iterate`

## Conclusion
Below 6 dB at both ears. The speaker cap limited it: each ear alone was within reach, both at once needed
nearly three times the cap, as the two speakers sound very alike at both ears.

## Next Step
The same run with the tone quieter (about 10 dB), so the anti-tones fit under the cap. If still capped,
the Mac closer to the head.
