# Experiment: first live always-on run

## Status
- `done`. 2026-12-27, about 18:19 to 18:21 UTC. Run by the user; read from the saved run.

## Purpose
Does `scripts/always_on.py` find a real tone, test the speakers and quiet it, with nothing measured at the ears?

## Method
150 Hz from the other Mac at volume 60. `python scripts/always_on.py`, main at ec89a4f.
Run `runs/always-on/20261227-181931-635079`.

## Results
Seconds from the start.

| Seconds | What happened |
| --- | --- |
| 18 | took the hum, 150.00 Hz, -47 dBFS at the MacBook |
| 18 to 38 | speaker test passed (the two tests 0.06 apart) |
| 39 to 53 | soft anti-tone, up to 0.021 of full scale, steady (phase 147 to 175 degrees) |
| 54 | `y`: full strength, 0.041, and the phase swung |
| 57 | the Mac's sound stalled; silent, then tested again |
| 80 to 99 | anti-tone 0.013 to 0.033, its phase wandering from one second to the next |
| 100 | `o`: off |
| 101 | a second stall; on again, but nothing was played before `q` at about 104 |

- No hum was left alone and `n` was not pressed. The log has no predicted drop.

## Limits
No words from the user yet and no microphone at the ears. One run, one tone.

## Decision
`tune`

## Conclusion
The soft stage behaved. At full strength the anti-tone did not hold its timing. A guess: it is then louder at the
MacBook than the hum (about 0.0053 against 0.0042), so a small error in the measured path leaks into the estimate of
the hum and makes it chase itself.

## Next Step
Check that guess in simulation with a path error, and find the cause of the stalls. Ask what was heard.
