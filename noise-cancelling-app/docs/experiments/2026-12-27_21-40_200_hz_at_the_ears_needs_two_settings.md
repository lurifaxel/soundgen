# Experiment: 200 Hz measured at the ears needs two settings

## Status
- `done`. 2026-12-27, 21:40 to 21:44 UTC (run by the user); analysed 21:45 to 22:15 UTC. Written afterwards.

## Purpose
[By ear failed four times at 200 Hz](2026-12-27_21-05_200_hz_read_at_the_wrong_pitch.md). Measure it at the ears.

## Method
`first_run.py` over Wi-Fi, commit 2028eaf, session `runs/sessions/20261227-214028-208800`, Mac volume 40, no camera.
Analysis of that run and of every saved two-ear measurement (58 readings of one tone, 26 and 27 December), then the
by-ear sliders computed against the measured paths. The throwaway scripts are not kept.

## Results
- Phone, separate settings per speaker: left 10.8 dB quieter, right 9.3 dB (predicted 11.9 and 15; the right one
  read from 4.7 to 24).
- One setting for both speakers: the ears need settings 2 dB and **98 degrees** apart. The best one leaves both only
  2.4 dB quieter.
- The full two-speaker setting needs 1.22 times the speaker limit; within it, 14.7 dB at both.

One setting for both, over all saved two-ear measurements:

| Pitch | Readings | Best one setting, worse ear, median | 10 dB or more |
| --- | --- | --- | --- |
| 100 Hz | 6 | 29 dB | all |
| 150 Hz | 38 (30 runs) | 24 dB | 92% |
| 200 Hz | 3 | 12 dB (36, 12, 2) | 2 of 3 |
| 300 to 460 Hz | 8 | 6 dB | 3 of 8 |

So **150 Hz is not a compromise between the ears**. In 3 of 30 runs there the ears needed nearly opposite settings;
whether the phone was really at both ears in those is not known. The
[earlier "one setting is enough at 200 to 240 Hz"](2026-12-27_18-40_why_200_hz_barely_cancelled.md) does not hold
for every place to sit.

Ways to two settings without the phone, computed for tonight's ears (worse ear):

| Way | dB |
| --- | --- |
| one setting for both | 2.4 |
| speaker paths saved from earlier runs, one number found by ear | 0.6 to 10, by which earlier run |
| tonight's own paths, the noise taken to be alike at both ears, one number by ear | 6.5 |
| sliders for one speaker at a time, perfect listener, 1 / 4 / 8 turns | 6 / 11 / 16 (mean of the ears) |
| the same, listener off by 2 dB and 15 degrees, 4 / 8 turns | 8 / 10 (median) |

A saved profile is no good: the speakers' paths to the ears change too much with where one sits. Sliders for one
speaker at a time need no profile.

## The sound that came and went
The user: "Quite clear, but varying. Sometimes it sounded like something turned on or off and it became even better,
and then drifted back a bit."

- The logged play commands stayed within about 30 degrees of the aim but at 0.65 to 1 of its strength. Predicted at
  the ears, that alone swings between about 6 and 14 dB. This fits the follower playing only as much as the faint
  hum seems to "fit" what it reads under its own, 12 dB louder, sound.
- Four times (about 163, 174, 185 and 188 s) it fell silent and faded in again. A replay of one shows a trial of the
  speakers refused ("not heard as at the speaker test"). The others are not explained: the follower's state was not
  logged. It is now (`followers` events).
- Not the cause: no retune after 84 s; the cap cut at most a few percent. Head movement cannot be told (no camera).

The full strength was therefore held only now and then. Not changed tonight: playing without listening on a faint
hum in ear mode is a change to what stops a runaway.

## Changed
By ear, from 175 Hz, the last screen offers "One speaker at a time": strength and timing for left, right, left,
right, from the setting found for both. Tried in simulation with tonight's measured paths only.

## Limits
One two-ear measurement at this place. The by-ear numbers are computed, with a made-up listener who hears both ears'
power together. The user thinks the other Mac may have stood about 3 cm further left than before.

## Decision
`tune`

## Conclusion
No single setting could work tonight. Two settings can, and can probably be found by ear in eight short sliders.

## Next Step
200 Hz by ear: two sliders as before, then "One speaker at a time".
