# Experiment: what tonight's log says about the silences (real Mac log and simulation)

## Status
- `done`. 2026-12-31, about 22:20 to 22:40 UTC. Log of the listening run (21:50 UTC) read with axel's approval; nothing
  played. Written afterwards.

## The log (`runs/always-on/20261231-215053-483201`)
- The kept setting for 150 Hz, found with the phone beside (9 dB quieter there), was 4.4 and 5.2 times what would
  cancel at the Mac, 4.6 for the two together.
- The hum was 0.0023 at the Mac's microphone. While playing, the microphone heard 0.009 to 0.013: **12 to 15 dB
  louder** than with nothing playing.
- The tested path held (0.31, 0.33, 0.34 at 80 to 83 degrees), so the Mac had not been moved.
- The stop fired at 81 and 102 s, each time with the hum normal once listened to alone.

The stop works out what the room does by taking our tone, as the path predicts it, from what is heard. With our tone 4.6
times the hum, a path 13% off reads as a hum grown 1.6 times.

## Simulation (made-up Mac, 0.94 s, path changing now and then after the speaker test)
| Kept setting, times | Path changes of 10 to 20% | Stop fired |
|---|---|---|
| 1 | | never (6 runs) |
| 2 | | never (6 runs) |
| 4.6 | 10% | 1 of 3 runs |

## Change
`always_on/saved.py` does not give back a setting of more than 2.5 times (the guess is up to 1.8), so the guess plays
instead. Its timing and speaker shares are still used for the quick start.

## What this gives up
At the spot the phone was, the kept setting was 9 dB quieter. A head anywhere else was not promised anything, and at
the Mac it was far louder. Whether a person at the desk was better off with it: only listening can tell.

## Next Step
On the Mac: the listening run again. `phone_beside.py` should perhaps say when what it found will not be kept in use.
