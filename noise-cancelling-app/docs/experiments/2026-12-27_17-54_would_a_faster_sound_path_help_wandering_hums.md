# Experiment: would a faster sound path help following a wandering hum? (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 17:50 to 18:00 UTC. Written after the runs.

## Purpose
The [ceiling](2026-12-27_16-20_ways_round_rushing_noise.md) and the
[Core Audio probe](2026-12-27_17-31_native_delay_probe.md) suggested a native audio loop for fridges: with
everything known and the microphone at the ear, recording 501131 allows far more at 50 ms than at 260 ms. Does a
real follower get any of it? Decide first: build only if it does.

## Method
Throwaway script: `ContinuousFollower` on the desk of `simulate_live_ears` (paths off as in
`simulate_continuous`), with the whole round trip simulated (the reading late by 60%, the sound out by 40%, and
the follower told the total). "Quick": readings of 0.2 s every 0.05 s; "quickest": 0.1 s every 0.02 s; pitch gain
lowered with them. 30 fridge and freezer recordings, 60 s each, dB(A) quieter at the ears after 20 s.

## Results
| Round trip and follower | 501131 | mean of 30 | at least 1 dB | at least 3 dB |
| --- | --- | --- | --- | --- |
| 260 ms, as today | 1.0 | 1.40 | 14 | 4 |
| 68 ms (PortAudio), as today | 1.4 | 1.56 | 16 | 4 |
| 52 ms (Core Audio), as today | 1.6 | 1.58 | 16 | 4 |
| 68 ms, quick | 2.0 | 1.61 | 18 | 4 |
| 52 ms, quick | 2.2 | 1.62 | 18 | 3 |
| 52 ms, quickest | 2.7 | 1.45 | 16 | 3 |
| 0 ms, quickest | 3.8 | 1.61 | 19 | 4 |

## Limits
What round trip the app's own stream has was not measured: it asks PortAudio for no particular delay. A real
microphone's noise would punish short readings more than the desk does.

## Decision
`discard` the native loop.

## Conclusion
The delay is not what limits following a fridge. Core Audio against PortAudio is 0.02 dB on average, and even no
delay at all gives 1.6. A follower reads tones over a stretch of time and smooths, which outweighs tens of
milliseconds; the ceiling assumed a predictor that needs neither. 501131, whose tone swells within a quarter
second, is the one that gains (1.4 to 2.2), and not the others.

## Next Step
None for delay. A real fridge through `scripts/compare_following.py` says what following gets today.
