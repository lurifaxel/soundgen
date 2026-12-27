# Experiment: why the first real comparison got so little (replay and simulation)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 15:05 to 15:45 UTC. Written after the runs.

## Purpose
[The first real comparison](2026-12-27_14-52_continuous_following_on_a_real_hum.md) read 2 to 4.5 dB. Why did the
gain measured just before each check not last, and what else in it was the software's doing?

## Method
Throwaway scripts on the four runs' `events.jsonl`, `report.json` and takes (`compare-following-20261227.zip` in the
project files): each tone's pitch and steadiness from the silent readings, the command against what those silences
ask for, the noise's phase at the phone from the off readings, and the Mac's readings while playing against noise
plus speakers. Changes were tried on `simulate_live_ears` and `simulate_continuous`.

## Results
**The noise holds still enough.** One pitch per tone fits all silent Mac readings of a run (~100 s) with a coherence
of 0.87 to 0.98, and the phone's off readings 0.86 to 0.99. No two of the tones were too close to tell apart.

**The speakers add what the model says.** At the check they added about as much as the noise at every tone. What
missed was the timing: 102 Hz was 15 to 20 degrees off when good (8 to 12 dB), weaker tones 30 to 65 degrees.

**Why the weaker tones' timing wandered.** At the Mac their anti-tones are heard up to 24 times as loud as their
noise. The speakers are heard 15 to 20% differently from the speaker test, and unevenly, so a reading of the noise
while playing is off by as much as the noise itself (240 Hz, run 145523: 1.0 times). The follower still moves phase
and pitch by those readings: the command strayed by up to 55 degrees (spread) from what the silences ask, and the
pitch used at 240 Hz ran from -0.19 to +0.29 rad/s where the noise's was -0.04.

**The bad fits** are not a software fault as far as this shows: at the allowed level a test tone adds about half as
much as the noise at 102 Hz, and the noise itself changes by 15 to 40% between readings.

**The speaker guard.** In simulation this hum's 204 Hz tone, which changes by about half from one reading to the
next, was silenced 99% of the time when the Mac hears its speakers a little quietly. Allowing a try to be off by what
the noise changes between silences (at most 25% of its level): silenced 4 to 22%, this hum 1.2 to 1.9 dB(A) at 0.3.
On 45 recordings no worse anywhere, and fewer runaway stops (2 and 3 instead of 4 and 7). Kept.

**The 6-times limit on continuous following.** With the speakers heard 5 times as loud, no limit made 36 of 49
recordings louder, up to 12 dB; with 12 times, 6. Kept at 6.

**Holding a drowned tone as heard in silence** instead of following it: worse in simulation (the pitch from a few
silences is not good enough). Listening in silence again every 4 s: with the Mac's readings off by 15% and the
speakers heard 3 times as loud, at least 1 dB(A) on 6 recordings instead of 3, and no change at 1 times. Not built:
the gain is small and unproven, and the faint tones would blink every few seconds.

## Changes
- The try after a silence allows for the noise's own changes (`solve/steady_follow.py`). Real effect not known.
- A check also reports the gain with the anti-tone steady, and per tone. No phone prompts when unattended.
- The comparison is two runs with one check each, about 4 minutes (`--twice` for four). Not timed on the Macs.

## Limits
One hum, one spot, four runs. The replay says where the command strayed, not that holding it right would have given
the dB the silences suggest. Nothing here has been heard on the Macs.

## Decision
`repeat` on the Macs with `python scripts/real_tests.py`.

## Next Step
Read the per-tone figures of the next run. If the weak tones still miss, try listening again to drowned tones, or a
microphone place where the Mac hears its own speakers less.
