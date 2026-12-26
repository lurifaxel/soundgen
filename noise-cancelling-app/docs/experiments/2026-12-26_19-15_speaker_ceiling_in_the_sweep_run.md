# Experiment: was the speakers' ceiling what held the ears at 6 to 7 dB? Read from the 19:00 run

## Status
- `done`. 2026-12-26. From `runs/live-ears/20261226-185945-161216/report.json`; no new sound.

## Results
In axel's sweep run the check gave 7.2 dB at the left ear and 5.9 at the right, with the anti-tone at its ceiling
(0.06) nearly all the time. Aiming again from the saved measurement, on paper:

| Aim | Output per speaker | Gain if the measurement were exact | with each path 10% off |
| --- | --- | --- | --- |
| as run (ceiling 0.06) | 0.06, 0.06 | 20 to 34 dB | 17 to 20 dB |
| ceiling 0.12 | up to 0.12 | 24 to 300 dB | 14 to 19 dB |
| ceiling 0.06, cautious (0.03) | about 0.045, 0.038 | 19 to 23 dB | 18 to 20 dB |

So the ceiling is not what held it at 6 to 7 dB, and raising it would likely make it worse. The two speakers reach
the ears much alike at 150 Hz (condition 12 to 42), and an exact aim plays them hard against each other. Why the
ears got far less than the paper figure is not known: the sweep's fit left 12 to 15% unexplained.

## Change
Live mode aims cautiously (`LIVE_CAUTION`), says once if the speakers are still at their limit, listens again when
it hears no tone at first, and the sweep asks for 15 cm each way. Ceiling and volume limit are unchanged.

## Decision
`tune`

## Next Step
A sweep run on the Macs, then `c`.
