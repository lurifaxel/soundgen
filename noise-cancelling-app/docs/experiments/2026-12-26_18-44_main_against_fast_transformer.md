# Experiment: main against the fast version, transformer only, louder

## Status
- `done`. 2026-12-26, two Macs, the phone as microphone. `runs/benchmark/20261226-184405`.

## Purpose
Rerun the comparison with the hum clearly above the room, after the fast version's delay fix (0088a0f).

## Method
`scripts/benchmark_live.py` on `transformer-120Hz.wav`, two runs per version (main, fast, fast, main), Mac volume 55.
The player was raised until the noise was 10 dB above the silent room in 90-1500 Hz at the phone: volume 28,
13.5 dB above.

## Results
dB quieter with cancelling on, median (both runs).

| Score | main | fast |
| --- | --- | --- |
| main tone, 120 Hz | 15.4 (16.1, 14.6) | 0.2 (-0.1, 0.4) |
| 90-1500 Hz, dB(A) | 1.6 (1.7, 1.6) | 0.9 (1.3, 0.6) |
| whole sound, dB(A) | -0.2 (-0.6, 0.2) | 0.9 (1.6, 0.1) |

In both fast runs 120 Hz was not cancelled: "the speakers sound too uneven around it, so it is left alone". By its own
readout it did work on 240, 600 and 720 Hz, often 5 to 15 dB.

## Limits
Does not show whether the delay fix works on the main tone, because that tone was never cancelled. The whole-sound
score is mostly the room.

## Decision
`tune`. Stay on main.

## Next Step
Check the fast version's uneven-speaker guard at 120 Hz on this Mac, then rerun.
