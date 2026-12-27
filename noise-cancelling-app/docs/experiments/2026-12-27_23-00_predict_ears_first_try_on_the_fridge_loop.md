# Experiment: predicting at the ears, first try on the fridge loop

## Status
- `done`. 2026-12-27, 21:56 to 21:59 UTC. Run by the user; read from the saved run.

## Purpose
First real run of `scripts/predict_ears.py`.

## Method
`sounds/fridge-hum-195Hz.wav` from the other Mac, turned down from 60 to 40 and then 20 because the user found it
too loud. main at bf9c9a4. Run `runs/predict/20261227-215627`.

## Results
The user: "Way too slow and too much work for me, it didn't seem to go anywhere?"

- The phone connected. It was never asked to record, so no ear was measured and no sweep or anti-noise played.
- The sound stalled 15 times.

## Limits
The run logs no steps, so what it waited for is not known. At volume 20 the loop may have been too faint to count
as a steady hum.

## Decision
`repeat`

## Conclusion
The run says nothing about whether predicting works.

## Next Step
Find the cause of the stalls. Log each step with its time, and say while waiting what is heard and what is needed.
Set the noise level by measuring instead of by the player's number.
