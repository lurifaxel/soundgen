# Experiment: always-on at full strength, its own sound and new places

## Status
- `done`, simulated only.

## Purpose
Two risks of starting at full strength. A 100 Hz by-ear run retimed itself on leftovers of its own anti-tone, which
was 24 dB louder at the microphone than the hum. And a new place where the desk guess does not fit may get louder.

## Method
1. Made-up Mac, 100 Hz hum at -68 and -48 dBFS, 90 s each: steady, off and on, Mac moved, speakers heard 30% off,
   hum stops, hiss as loud as the hum, sound system delay reported 0.25 s wrong.
2. 1200 made-up rooms (100, 120, 150 Hz): a rating fitted on half from what the speaker test can know (how loud each
   speaker reaches the microphone, and the phase between them), tried on the other half, with the third rated worst
   played at half strength.

## Results
- No drift in any case: the anti-tone was at most 1.4 times the hum at the microphone, its timing moved at most
  7 degrees after fading in, and it went quiet when the hum stopped.
- Always-on's strength comes from the measured speaker path, so the anti-tone at the microphone is the guess's gain
  times the hum: 1.4 times at 100 Hz, under 2.3 up to 160 Hz. The by-ear run's was about 16 times.

| Made-up rooms | 3 dB quieter or more | 1 dB louder or more |
| --- | --- | --- |
| all at full strength | 29% | 11% |
| third rated least likely to help at half | 27% | 10% |
| third rated likeliest louder at half | 25% | 8% |

## Limits
The by-ear run's own log was not replayed. Simulated rooms have simpler echoes than a real one.

## Decision
`keep` as it is. The by-ear fix is not needed here, and softening by the speaker test trades about as much as it saves.

## Next Step
Ears decide whether a place fits: `y` or `n`, or the space bar.
