# Experiment: how loud can the MacBook play 50 to 200 Hz before distorting?

## Status
- `done`
- Start time: 2026-12-25:13-51 UTC
- End time: 2026-12-25:13-55 UTC
- Written afterwards, from the saved results. The person said yes to the sound at 13:50 UTC.

## Purpose
Pick the lowest pitch worth aiming at with the MacBook's own speakers.

## Hypothesis
The speakers play cleanly at the anti-tones' cap down to somewhere near 100 Hz.

## Control
The room with nothing playing, at each pitch.

## Variable
Pitch (50 to 200 Hz), level (.0075 to .06, the cap), speaker.

## Primary Metric
The highest clean level: harmonics under 5% of the tone and no more than 10% short of the level asked.

## Stop Condition
Up the levels per tone until one distorts.

## Setup
MacBook alone on power, its speakers and microphone, volume 40, headphone jack empty, main at `3bef672`.
Saved as `runs/speaker_floor/20261225-145457.json`.

## Run Command
`python -m noise_cancelling.speaker_floor`

## Results
| Pitch | Left clean to | Right clean to |
| --- | --- | --- |
| 50 Hz | none (11% harmonics at .0075) | not heard |
| 60 Hz | none | none |
| 70 Hz | .015 | .015 |
| 80 Hz | .0075 | .03 |
| 90 to 200 Hz | .06 | .06, except 120 and 200 Hz flagged by level only |

The two flags on the right (120 and 200 Hz) had no harmonics; the level measure swung -90% to +23% elsewhere,
so they are taken as a measurement effect, not distortion (moderately sure). At 100 Hz and .06 the MacBook's
microphone heard .0033 of the left speaker and .0026 of the right.

## Decision
- `promote`: aim at 90 to 200 Hz.

## Conclusion
Clean at the cap from 90 Hz up; 70 and 80 Hz only quietly; 50 and 60 Hz unusable. This says nothing about
how loud the tones are at the ears. By the hum measured on 2026-12-24 (ear paths .0056 to .0105 per unit, hum
6e-4 at the ear), the cap only just matches that faint hum from the usual seat.

## Next Step
With the phone, measure what 90 to 200 Hz reaches at the ears.
