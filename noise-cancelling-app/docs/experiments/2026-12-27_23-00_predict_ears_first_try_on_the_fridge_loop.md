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

## The stalls, looked into afterwards (simulated and from logs, nothing played)

- **Likely cause:** `predict_ears.py` opened its stream asking for the lowest latency (`latency=0.0`) with 5 ms
  blocks and a Python callback. `lessons.md` already said that `low` stalls on this MacBook and to keep the default.
  The ear mode and always-on streams ask for none.
- **Not the work beside it:** the real callbacks take 0.2 to 0.4 ms a block. Woken on the block's clock in the
  cloud container, beside the waiting loop's work (hum check, a spawned program, and in half the rows a refit of the
  filters), they finished at most 5.2 ms after their time over 40 s a row. A buffer of one 5 ms block has no room
  for that; the default latency has. Core Audio and `osascript` cannot be reproduced there, so this is not proof.
- 15 stalls in about 2.5 minutes is also about one per volume check (every 10 s, it starts `osascript`). The other
  apps check as often with the default latency.
- **Always-on's two stalls** were in its first run, when a step took up to 670 ms on 48 kHz sound. It has listened
  at 4 kHz since, and the four later runs (about 500 s) logged none. It never set Python's thread switch interval.
- **Changed:** every duplex stream is now opened by `play/mac_audio.open_duplex`: no latency asked for, threads
  switch every 0.5 ms. Not yet run on a Mac.

## Parked

2026-12-27: the method is parked. The user will not run this test again: "Way too slow and too much work for me, it
didn't seem to go anywhere?" In simulation at real levels it averages 1.7 dB on 30 fridges against the tone
follower's 1.6 on a simpler desk (`2026-12-27_20-33_softer_sweeps_one_command_at_real_levels.md`), which does not
pay for measuring both ears with the phone first. The code and its test stay; nothing else depends on it.
