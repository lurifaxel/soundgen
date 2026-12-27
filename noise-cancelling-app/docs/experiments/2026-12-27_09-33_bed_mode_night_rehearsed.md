# Experiment: a first bed mode, rehearsed through a made-up night (simulated)

## Status
- `done`. Simulation and made-up desk only, nothing was played. 2026-12-27, about 09:22 to 09:35 UTC.

## Purpose
Build bed mode from [the bedside simulation](2026-12-26_23-07_bed_mode_simulated.md) and see that it stays
gentle and recovers through a night.

## What bed mode does
`Bed.command`: asks which ear is up, measures that ear only, closes the camera, black screen, Mac kept awake.
`solve/night.py`: anti-tones fade in from half over 15 s, drop to half for 5 s after the Mac hears something
between 1 and 8 kHz at 3 times the usual level, and each speaker plays at most 1.5 times what was measured.
The follower itself is unchanged.

## Method
`python -m noise_cancelling.simulate_night`: the real speaker test and follower, a 150 and 300 Hz buzz, one ear,
made-up time, six minutes. Head moves are guessed changes to the paths, not the ball-head model.

## Results, simulated
| Stretch | Bed mode, dB quieter | As in the day | Loudest anti-tones against the hum, bed (dB) |
| --- | --- | --- | --- |
| Settled | 27.8 | 27.8 | -0.2 |
| Head shifted 2 s ago, with a rustle | 6.3 | 17.4 | -5.0 |
| Later after the shift | 17.7 | 17.7 | +0.3 |
| Fridge just back | 4.4 | 6.6 | -2.8 |
| Fridge back | 17.7 | 17.7 | +0.3 |
| Turned over | 0.6 | 0.6 | -3.7 |
| Voice | 0.8 | 0.5 | -4.9 |
| Hum twice as loud | 0.1 | 0.0 | -7.2 |

- The ear never got louder than with nothing playing.
- **The rustle fade costs quiet and bought nothing here:** the anti-tones were already no louder than the hum.
- **A hum that doubles ends the night.** The runaway guard silences everything for good, in the day too.
- **Turning over loses the quiet** until the ear is measured again.

The quiet figures are a ceiling: the made-up paths are known to 5% and there is little noise.

## Limits
No real speakers, camera or room. A real turn also changes what the Mac's microphone hears. The dark window was
looked at on Linux without a window manager, not on a Mac. Full screen, `caffeinate` and the green camera light
were not tried.

## Decision
`promote` to a real try.

## Next Step
On the Mac: `Bed.command` with `sounds/buzz-150Hz.wav` playing across the room. Then decide on the two open
points: whether the rustle fade is worth its cost, and whether a louder hum should make bed mode measure or
listen again instead of staying off (a change to a safety stop, so not made).
