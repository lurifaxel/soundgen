# Practice runs: why the fan's faint tones get almost nothing

Simulated only (`scripts/practice_run.py`, scenario `fan`, real reference recordings, no sound played).
Follows [the fixes note](2026-12-25_00-11_practice_fixes.md). Written afterwards from throwaway scripts that
measured each tone at each ear and changed follower settings.

## Result, 20 seeds on main after PR 94

Runs reaching 6 dB on every tone at both ears: **0 of 20**. No code change came out of this, so the share
after is also 0 of 20.

| tone | left ear dB | right ear dB |
|---|---|---|
| 100 Hz | 10.4 to 12.2 | 11.4 to 12.9 |
| 125 Hz | 0.4 to 0.7 | 0.5 to 0.8 |
| 166 Hz | -0.1 to 0.8 | -0.1 to 0.5 |

Over all tones each ear gets 5.7 to 6.3 dB.

## Causes, separated

- **The faint tones wander.** In the 60 s fan recording, a reading 0.6 s old predicts 125 and 166 Hz to about
  5 dB (100 Hz: 15 dB), even with perfect calibration. The practice's copy of the recording is smoother,
  about 9 dB, so practice is likely too kind.
- **The follower's own check silences them 40 to 50% of the scored time** (it takes the wandering for a
  change on the desk). Silent half the time caps the gain at 3 dB.
- **Removing checks does not help.** Without the silences' backoff: still about 0 dB. Without the jump and
  level checks, or with the runaway guard off too: the anti-tones overshoot the noise 1.3 to 2.8 times and
  gain nothing or make it louder. So the protection was left as it is.
- **Not measurement accuracy:** the ear's noise ratio is within 2% of the truth and the misfit is at most 0.11.
- **Not the speaker limit:** the largest command was 0.9 of the limit.
- **Not the runaway guard's muting:** nothing was muted in these 20 seeds.

## Faster corrections

Reading every 0.37 s instead of 0.6 s (settle 0.22 s, window 0.15 s), 4 seeds: 125 Hz rises to 2.2 to 3.6 dB,
166 Hz stays about 0. Not shipped: it misses 6 dB, and 0.22 s of settling leaves little over the Mac's
measured 0.19 s round trip.

## What follows

Three tones at 6 dB each does not look reachable with this fan and this way of correcting. Options: a noise
whose tones are steady, judge the milestone on the strong tone, or a sample-by-sample feed-forward filter
(the recording allows about 6 to 7 dB on the faint tones with a 0.3 s old reading).
