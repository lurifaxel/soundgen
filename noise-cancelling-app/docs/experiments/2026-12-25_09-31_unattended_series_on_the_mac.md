# Experiment: first unattended series on the Mac, one spot, tones the Mac plays

## Status
- `done`
- Start time: 2026-12-25:09-31 UTC
- End time: about 09:55 UTC

## Purpose
Real tests while the person is away: cancelling on the real speakers at one spot, by pitch and over minutes.
The person wrote "ready", as the OK to play test sounds at volume 40 and record the room.

## Hypothesis
The pipeline cancels a tone at the phone by 6 dB or more on real hardware.

## Control
The phone with the anti-tones off, in the same run.

## Variable
Pitch: 150, 200, 300, 400, 600 Hz. One run of 14 checks at 200 Hz.

## Primary Metric
dB quieter at the phone.

## Stop Condition
`scripts/unattended_run.py`'s own.

## Setup
MacBook on battery, phone propped where the left ear would be, volume 40, probe 0.06. The noise is the
Mac's own left speaker, so this is the easy case and does not count for milestone 1. One spot, no head.
Code `69a767f`.

## Run Command
`python3 scripts/unattended_run.py`

## Results
| Tone | dB at the phone |
| --- | --- |
| room's own tone | none found, so the cancelling tests on it were skipped |
| 150 Hz | 12.9 (checks' readings 11 to 20) |
| 200 Hz | 24.7 |
| 300 Hz | failed: "test tones answered differently depending on level" |
| 400 Hz | 18.3 |
| 600 Hz | 23.5 |
| 200 Hz, 14 checks | 14.3 to 28.1, typically about 17; no fade |

No sound stalls and no recoveries. At 150 Hz the speakers answered 18% differently at half level.

### Why 300 Hz failed
The app also picked up a faint second tone at 130.7 Hz, about 22 dB below the first. Refitting the saved
holds: the 300 Hz tone was clean (2 to 6% unexplained, level effect 0.01 to 0.03); the faint one gave the
level effect of 0.7 to 1.3 that stopped the run, and 25 to 42% unexplained. There was almost no noise at
130.7 Hz to measure it against.

## Decision
- `promote`: the Mac-tone runs now look for one tone only. 300 Hz is run again.

## Conclusion
Cancelling works on the real hardware at one spot. A faint second tone can stop a run that looks for
several, which matters before milestone 3.

## Next Step
`python3 scripts/unattended_run.py --only pitch`
