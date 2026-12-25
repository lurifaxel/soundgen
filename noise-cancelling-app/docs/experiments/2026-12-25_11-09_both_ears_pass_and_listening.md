# Experiment: both ears on the outside tone, then listening

## Status
- `done` for the ear checks, `aborted` for the blind test. Written afterwards, from the saved results.
- Start time: 2026-12-25:11-09 UTC
- End time: 2026-12-25:11-15 UTC

## Purpose
Listen to the cancelling (milestone 7), with the same setup as the run of 10:57.

## Hypothesis
Both ears get 6 dB, and the person can tell blind whether the anti-tones are on.

## Control
The same ear with the anti-tones off.

## Variable
Ear; in the blind test, anti-tones on or off.

## Primary Metric
dB quieter at each ear; rounds right out of 8.

## Stop Condition
The end of the guided run.

## Setup
400 Hz from a second phone, volume 40, code `ec78043` (with sound blocks of 2048 samples), room
"arvids gamla rum". Session `20261225-110911-361339`.

## Run Command
`python3 scripts/live_run.py --no-camera --debug --max-tones 1 --listen`

## Results
| Ear | dB | Readings |
| --- | --- | --- |
| Left | 11.3, passes | 13.7, 11.9, 9.4 |
| Right | 9.9, passes | 6.1, 16.1, 14.0 |

Forecast 20 dB or more at both ears; about 70% of the speaker cap. No stalls, no safety stops. The first
right-ear hold was unsteady and was done again. The anti-tones were switched off and on by hand (11:14:30 to
11:14:55). The blind test started at 11:15:03 and was interrupted at 11:15:18 with no round answered.

## Decision
- `iterate`

## Conclusion
6 dB at both ears on an outside tone, once. No blind score yet. The one run with the longer sound blocks had
no stalls, which is too little to say they help.

## Next Step
The same run again, answering all the blind rounds.
