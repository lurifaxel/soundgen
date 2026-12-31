# Experiment: carrying on through a sound stall (past data and simulation)

## Status
- `done` (nothing played or recorded). Cloud container, 2026-12-31, about 21:05 to 21:30 UTC.
  Note written afterwards, from the printed results.

## Purpose
The other thread's real run tonight saw always-on stall with nothing dropped. Are those real, and what to do?

## Past data
`buffer-check2-20261228-0914`, one run, 150 Hz, path measured at the microphone:

| Stall (both stamps moved) | Path phase before and after | Predicted if the speakers are that much later |
|---|---|---|
| 21 ms | -27 to -80 degrees | -54 |
| 17 ms | -81 to 72 degrees | about 153 (at 17.2 ms) |

So they are real stalls, the delay in samples grows by the stamps' shift, and their difference does not show it.
Two events at one frequency.

## Change
`MacAudio.late_sec` sums such shifts (both stamps alike within 1 ms, nothing dropped). Always-on turns each path by
it after a stall, drops a speaker check in progress, and checks again 5 s later at short delays.

## Result (made-up Mac, recordings in `sounds/`, stalls of 17 ms at 40, 55 and 70 s, drop in 90 to 160 Hz from 40 s)
| Recording, 0.18 s delay | Before | After | Worst second before / after |
|---|---|---|---|
| buzz-pump-100Hz | -2.5 dB | 3.0 dB | -10.8 / -3.8 |
| freezer-buzz-196Hz | -4.0 | 0.3 | -14.3 / -3.9 |
| buzz-150Hz | 2.1 | 2.8 | same |
| machine-hum-120Hz | 1.7 | 2.0 | about the same |
| fridge, glide, transformer | same | same | same |

At 0.94 s delay the same way round: no recording worse, buzz-pump -0.1 to 2.3, freezer -1.3 to 0.1.
A made-up pure tone was already handled before (measured anew as it faded back).

## Limits
Simulated stalls are made as the data above says; only a real stall can confirm. Ear mode still stops on a stall.
A stall with dropped audio is handled as before.

## Next Step
On the Mac: the `stall` line in `docs/real-tests.md`.
