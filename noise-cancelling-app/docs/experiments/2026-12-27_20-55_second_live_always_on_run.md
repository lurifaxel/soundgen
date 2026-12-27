# Experiment: second live always-on run

## Status
- `done`. 2026-12-27, about 19:52 to 19:54 UTC. Run by the user; read from the saved run.

## Purpose
In [the first run](2026-12-27_19-20_first_live_always_on_run.md) the anti-tone lost its timing at full strength and
the test tones came back. Are both fixed?

## Method
150 Hz from the other Mac at volume 60. `python scripts/always_on.py`, main at 2cdd725.
Run `runs/always-on/20261227-195221-335342`.

## Results
The user: "It was good".

| Seconds | What happened |
| --- | --- |
| 18 | took the hum, 150.00 Hz, -47 dBFS at the MacBook |
| 18 to 26 | speaker test |
| 28 to 44 | soft anti-tone up to 0.016 of full scale, steady (155 to 170 degrees) |
| 45 | `y`: up to 0.032, phase 154 to 155 degrees for 8 s |
| 54 to 58 | some drift (162 to 182 degrees) |
| 59 to 63 | off |
| 65 to 69 | on again, up to 0.034, steady at -121 degrees; then quit |

- No stalls, no safety stops, `n` not pressed. The log has no predicted drop.
- The new phase after off and on goes with a changed pitch estimate (150.0024 to 149.9987 Hz), which moves the
  reference the phase is counted from. So it is not by itself a change in the sound.

## Limits
No microphone at the ears. About 70 s, one tone.

## Decision
`promote`

## Conclusion
Full strength held its timing this time, the speaker test was short and did not come back, and the user liked it.

## Next Step
Try it on a recorded hum (`go`) and for longer.
