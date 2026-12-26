# Experiment: an ear measured from about 1.5 s of the phone's raw sound, and a sweep that stops by itself

## Status
- `done` in simulation, 2026-12-26. Not yet run on the Macs: the phone was charging.

## Method
- `solve/raw_hold.py`: the speakers take turns at the noise's own pitch (silent, silent, left, right, 0.33 s each);
  the phone's raw recording is read in 20 ms blocks; the unknown delay from the Mac's switching to the phone's
  hearing is found by fit. The second silent turn is needed: with three turns a delay one turn out fits as well.
- A made-up recording: echo with a 58 ms time constant, 0.21 s delay, hiss, a slowly turning pitch.
- `sweep_fit.good_enough`: the sweep stops once it went 6 cm sideways and 10 cm forward and back, leaves at most
  20% unexplained and the latest four readings changed the answer by at most 12%.

## Results
| Slice of the made-up recording | predicted dB, median / worst tenth |
| --- | --- |
| 1.5 s (one round) | 27 / 22 |
| 2.8 s | 34 / 30 |
| 4.1 s | 34 / 32 |

The simulated sweep stops by itself at both ears and still predicts more than 12 dB at each.

## Limits
The hiss is a guess, the echo a single decay, and the Mac's switching exact. The sweep's stopping limits have not
met a real sweep (the 19:00 one left 12 to 15% unexplained).

## Decision
`tune`: try on the Macs before it replaces anything.

## Next Step
`python scripts/raw_hold.py --volume 55` with the phone propped by an ear, then a sweep run with the early stop.
