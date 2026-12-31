# Experiment: how much of always-on's 0.94 s delay is ours, and running it short (simulated)

## Status
- `done` (simulation and reading code; the Mac has not run it)
- Start time: 2026-12-31 about 17:45 UTC
- End time:   2026-12-31 about 18:15 UTC (note written afterwards, from the printed results)

## Purpose
Always-on took 0.94 s from speakers to microphone, ear mode 0.17 to 0.19 s on the same Mac.

## Where the delay comes from
About 0.75 s is our own request: blocks of 2048 samples and 0.25 s latency each way
([added against stalls](2026-12-28_07-51_always_on_stalls_unattended.md)). With the default stream the Mac measured
[0.17 to 0.19 s](2026-12-24_19-10_delay_and_stalls.md). The request was not idle: without it one run of about 70 s had
3 dropouts that macOS also logged as overloads, with it none. Earlier always-on runs of about 500 s without it had none.
Core Audio's overloads cannot be reproduced here.

## Setup
`DELAY=<samples> python scripts/simulate_recovery.py`, and the same for `simulate_always_on_sounds.py`.

## Result
| | 0.18 s | 0.45 s | 0.94 s |
|---|---|---|---|
| New tone, 9 dB at | 9 s | 11 s | 15 s |
| Kept tone, 9 dB at | 5 s | 5 s | 6 s |
| Settled drop, one hum, 8 seeds | same spread as at 0.94 s | - | - |
| Mac moved a lot or turned: back after | 12 to 14 s | 13 to 16 s | 14 s |
| Mac moved a little, while playing | stays at 3 to 5 dB | mixed | back to 8 to 34 dB |

The last row is the one loss: at a short delay a slightly wrong path settles quietly instead of swinging, so nothing
says the speakers should be checked again. Starting the app again fixes it.

## What changed
`always_on/buffers.py`: always-on starts on the default stream. At the second dropout it reopens with the large buffer,
checks the speakers again and carries on. `--big-buffer` and `--no-big-buffer` force either.

## Risk
On a busy Mac: up to two dropouts, each a few seconds of silence, then about 10 s of silence while it switches. The
loudness limit and runaway stop are unchanged.

## The real run only has to confirm
Run `./.venv/bin/python scripts/always_on.py` for 3 minutes. It prints `sound delay` (expected about 0.2 s) and says if
it widened the buffer. The log keeps each dropout. This replaces step 4 (`--no-big-buffer`) of the earlier test.
