# Experiment: can the phone calibrate while the anti-tone keeps playing?

## Status
- `done`, simulated; phone noise taken from saved takes.

## Purpose
The listener: calibrate more with the phone at the ears without interrupting the cancelling. Instead of today's
silence and test tones, vary each speaker's anti-tone a little and solve for the best setting.

## Method
`python -m noise_cancelling.simulate_phone_while_running`: 150 made-up rooms at 100 and 150 Hz, both speakers moved
by a share of the playing command (all four sign pairs, 0.75 s each), phone at one ear then the other, clock drift
to 1 degree a second, 1 degree of hand movement per reading. "Today's way" is silence and each speaker alone at
about the hum's level, the same time. Phone noise: residual of each saved phone take (`ear-data.zip`, 10 takes).

## Results
- Noise per reading in the saved takes at 150 Hz, as a share of the hum: 0.015 to 0.04 in good takes, 0.1 to 0.4
  in bad ones.

| phone noise | variation | tone swells by | seconds per ear | while running | today's way |
| --- | --- | --- | --- | --- | --- |
| 0.03 | 0.25 | 4 dB | 24 | -12.3 dB | -13.3 dB |
| 0.03 | 0.5 | 9 dB | 12 | -13.1 dB | -13.3 dB |
| 0.10 | 0.25 | 4 dB | 24 | -9.7 dB | -13.3 dB |
| 0.10 | 0.5 | 9 dB | 24 | -11.1 dB | -13.3 dB |
| 0.10 | 0.1 | 2 dB | 24 | -4.8 dB | -13.3 dB |

Median change at the ears; the guess alone gave -1.4 dB, the best two speakers can do -13.3 dB.

## Limits
Made-up rooms. Today's way is idealised (no retakes, exact phone position). The saved takes' residual mixes phone
noise with head movement.

## Decision
`discard`: a variation small enough to ignore is clearly worse, and one that matches today's is as audible as the
test tones and takes longer.

## Next Step
Keep today's short measurement, with the cancelling paused for it, or the phone left beside the head.
