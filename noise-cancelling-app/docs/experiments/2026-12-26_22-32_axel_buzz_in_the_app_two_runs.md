# Experiment: the three-tone buzz in the one-button app, twice

## Status
- `done`. 2026-12-26. Written afterwards from the saved logs.

## Purpose
axel listens to the buzz (150, 300, 450 Hz) being cancelled at their own ears.

## Method
`Quiet.command`, Mac volume 70, `buzz-150Hz.wav` from the other MacBook at volume 26. Runs
`runs/user/20261226-223238-532184` (main 939ff34) and `-223945-189852` (main e25c5ae). The phone's takes are saved.

## Results
dB quieter, built-in check, at 150 / 300 / 450 Hz.

| Run | Start | Left | Right | Misfit, worst tone (L, R) | Quiet after |
| --- | --- | --- | --- | --- | --- |
| 223238 | measured | 20 / 28 / 8 | 19 / 11 / 0.0 | 0.42, 0.09 (retried from 0.35) | 45 s |
| 223945 | saved | | | | 20 s |
| 223945, measured again | | 20 / 25 / 20 | 22 / 21 / 11 | 0.07, 0.06 | |

- 223238 refused the single tone's calibration (another pitch) and **left 450 Hz out**.
- 223945 reused the buzz calibration without the phone (apart 0.025), then all three tones were cancelled.
- No anti-tone dropped out in 29 and 28 readings, no stalls; speakers below their limit.
- Camera: the head moved 9 to 26 mm between takes; phone 1 to 3 cm within a take.
- axel, after 223238: "Much better. Not sure if I could hear the anti-tones at all. It felt like about half of the buzz
  dropped off (or rather came back when I turned anti-tones off)."
- axel, after 223945: "I'm impressed, that's better".

## Limits
Built-in readings, no `c` check. One reading every 1 to 2 s, so a shorter dropout would be missed.

## Decision
`keep`

## Next Step
See why 450 Hz read nothing at the right ear the first time.
