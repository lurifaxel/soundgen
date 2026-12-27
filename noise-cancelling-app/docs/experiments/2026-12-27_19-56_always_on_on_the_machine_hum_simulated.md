# Experiment: what will always-on do with the machine hum?

## Status
- `done`, simulated, while the listener was starting the real run.

## Purpose
Say what to expect from `scripts/always_on.py` on `sounds/machine-hum-120Hz.wav`.

## Method
The live app (main at 2cdd725) on the made-up Mac, the recording as the room's sound, its tones scaled to the
levels the MacBook heard in the compare-following runs (102 Hz 0.0055, 120 0.0017, 153 0.0009) and speaker paths
of about the measured size. 116 s, then `y`, then 60 s of steps. One seed; throwaway script, not committed.

## Results
- Took 102.3, 120.0 and 153.5 Hz.
- The speaker test failed with "something else was too loud" again and again (two tries disagreeing). 102 Hz passed
  on the fifth attempt, at 139 s of sound; 120 and 153 never did. Each retry stops the playing anti-tone.
- 102 Hz after that: on 26 of the last 30 s, -5 dB at the made-up ears, timing 20 degrees off.

## Limits
Ears are taken to need the profile's guess times 1.2 at +0.3 rad. Speaker paths and levels are approximate.

## Decision
`tune`

## Conclusion
A wavering hum with several tones is likely to keep the speaker test from passing. A guess at why: the other tones
and the wavering 102 Hz change between the two tries.

## Next Step
Read the real run's log. Then let the test pass on a wavering hum, and not silence what plays while it retries.
