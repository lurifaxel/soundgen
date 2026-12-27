# Experiment: why the narrow slider was hard, and the change

## Status
- `tune`: built and rehearsed, not yet tried with sound. 2026-12-27, about 15:10 to 15:40 UTC.

## Purpose
In [axel's two runs](2026-12-27_14-45_first_slider_try.md) the timing took most of the time: in the second, about
15 sweeps from end to end of the narrow range in 68 s, then 22 s after "Search wider". 110 s in all, against 160 to
180 s the first time. The result, +5.5 dB and 24 degrees, was inside the narrow range.

## Found in the code
- The slider was read once per reading of the noise, every 0.6 s, so the sound moved in steps and up to about 0.8 s
  behind the hand. Sweeping 90 degrees in 4.5 s, that is about 12 degrees a step.
- A short range has no clearly loud side to compare with. This is a likely reason, not shown.
- The levels of the two runs were +5 dB; the start was +8 dB. A wrong level makes the timing's quiet spot fainter.

## Changed
- The slider is read every 50 ms and the sound set at once. While it moves, the follower plays the held noise and
  judges nothing it hears; 1.5 s after it stops, it follows as before, safety checks included.
- The timing slide goes all the way round again, with the likely part stretched over the middle, which is marked
  "likely here". "Search wider" is only left for the strength.
- Start: +5 dB and 40 degrees. If the strength ends more than twice as far up or down, both slides come once more.

## What a timing error costs
With the right level, one anti-tone at one spot leaves |1 - e^(i error)| of the noise: 10 degrees off allows at most
15 dB there, 20 degrees 9 dB, 30 degrees 6 dB. The two runs ended 20 degrees apart.

## Not done
A simulated listener matched to the two runs (lag, poor memory for loudness): two runs cannot pin its parameters
down, so its times would be guesses. A sweep that runs by itself with a key press was not built either.

## Next Step
`python scripts/quiet.py --by-ear`. The log has every slider movement and the seconds per slide.
