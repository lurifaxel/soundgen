# Experiment: both ears with the head closer to the Mac

## Status
- `done`. Written afterwards, from the saved results.
- Start time: 2026-12-25:10-57 UTC
- End time: 2026-12-25:11-01 UTC

## Purpose
Milestone 1: 6 dB quieter at both ears on a noise the Mac does not make.

## Hypothesis
Closer to the Mac the speakers are stronger and more different at the two ears, and both get 6 dB.

## Control
The runs of 10:35 and 10:45.

## Variable
The head's distance (the person moved closer, chin about straight above the Mac's front edge; the Mac may
not have moved) and the tone's level (louder again).

## Primary Metric
dB quieter at each ear.

## Stop Condition
The end of the guided run.

## Setup
400 Hz from a second phone, volume 40, code `c1bf36f`, room "arvids gamla rum". Session
`20261225-105722-815527`; `105646` before it was stopped by hand.

## Run Command
`python3 scripts/live_run.py`

## Results
| Ear | dB | Readings | Forecast | Speaker paths L, R |
| --- | --- | --- | --- | --- |
| Left | 14.7, passes | 9.9, 38.1, 31.2 | 17 | 0.021, 0.014 |
| Right | 5.7, too close to call | 5.5, 5.8, 5.7 | 8 | 0.017, 0.013 |

The anti-tones were at 83 to 89% of the cap; cancelling both ears fully needed about 1.5 times the cap on the
right speaker. No stalls while measuring or cancelling (four after it finished), no warnings. The tone was
8 dB louder at the Mac than at 10:35 and the anti-tones raised the level there only 1.5 to 2.4 times.

## Decision
- `iterate`

## Conclusion
The left ear passes on an outside tone for the first time at both-ears cancelling; the right is 0.3 dB short,
held by the cap. The gain comes mainly from the speakers sounding more different at the two ears (fairly
sure). It was not the half-distance case predicted from the 10:35 paths: the paths changed by 3 dB or less.

## Next Step
The same position with the tone about a third quieter.

## Afterwards
The person decided to treat milestone 1 as good enough and move on to listening. It is not a pass of the
criterion (6 dB at both ears, twice). Not shown: a real low hum, and a normal sitting distance (here the chin
was about above the Mac's front edge).
