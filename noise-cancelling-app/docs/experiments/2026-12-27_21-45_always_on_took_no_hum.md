# Experiment: why did always-on take no hum?

## Status
- `done`. A real run, read afterwards.

## Purpose
On the machine hum always-on did nothing for 97 s, though the same file was taken after 18 s earlier.

## Method
2026-12-27 21:39 UTC, main at 2028eaf, run `runs/always-on/20261227-213741-243632` (`always-on-20261227-2137.zip`).
The listener: "Don't think 1 worked at all?"

## Results
- No tone taken, no error, no stall in the log. No microphone levels either.
- The log's step times: 29 of 77 steps were exactly 59247 samples, one more 58566. `int(59247 / 48000 * 48000)`
  is 59246. The app fetched the sound by seconds, so those steps came back one sample short of where it left off,
  which it took for a gap and threw away all it had heard. A take needs 16 s unbroken.
- The two earlier runs had no such step length (0 of 34 and 0 of 45). The made-up Mac's blocks never made one.
- A test with that step length fails on the old code and passes now.

## Changes
The sound is fetched with half a second to spare and cut at the exact sample. While nothing plays, the app prints and
logs every 5 s the microphone level, the loudest low pitches and why each is not cancelled; lost sound is logged.

## Limits
The cause follows from the step times; the microphone's level in that run is unknown.

## Decision
`keep`

## Conclusion
A rounding slip, present since the first live version. Which step length a run gets is chance.

## Next Step
A real run on the machine hum.
