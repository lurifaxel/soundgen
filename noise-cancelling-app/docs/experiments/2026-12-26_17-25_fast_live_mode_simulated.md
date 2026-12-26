# Experiment: the fast live mode, simulated

## Status
- `done` (made-up time, no sound). Written as the results came in. 2026-12-26, about 17:00 to 17:25 UTC.

## Purpose
Does streaming the phone's sound and computing the anti-noise continuously (`stream_live.py`, branch
`claude/fast-loop`) reach the offline estimate: 2.5 dB(A) on the fridge at 0.26 s delay, against -1.0 today?

## Run command

    python -m noise_cancelling.simulate_stream 501131.mp3 593986.mp3 648726.mp3

Commit: the one that adds this note. 5 tones, one minute (11 s for the transformer), scored A-weighted on the
whole sound after 12 s. The desk: one flat path, no echoes, clocks 12.4 ppm apart, phone blocks 40 ms late.
"Loop" is from a sound being rendered to it being at the phone; the real one is not yet known.

## Results, dB(A) quieter

| Recording (unlooped original) | today (replayed) | loop 0.1 s, hold | loop 0.1 s, linear | loop 0.26 s, hold | loop 0.26 s, linear |
|---|---|---|---|---|---|
| fridge | -1.0 | 1.8 | 2.8 | 0.4 | 1.3 |
| freezer | 2.1 | 2.9 | 3.4 | 2.1 | 3.4 |
| transformer | 3.3 | 2.9 | 2.9 | 2.8 | 2.8 |

The drift between the clocks was estimated at -11 to -14 ppm from the timing hisses.

## Decision
`promote` to a real run, compared with main.

## Conclusion
- The fridge goes from louder to 1.3 to 2.8 dB quieter, depending on how long the real loop is.
- The linear predictor matters on the fridge (about 1 dB) and little on the others.
- The transformer does not gain over today's mode here.

## What it took
- The speakers' path is measured with test tones 5 Hz to each side of each noise tone. A test tone on the tone
  itself cannot be told from the noise, which changes while it is measured.
- Tones close in pitch are fitted together, after the speakers' own sound is taken away.

## Next step
Run `scripts/benchmark_live.py` on main and on the branch, on the same desk, one after the other. The program
prints how long a sound takes from the Mac to the phone and back; rerun the simulation with that.
