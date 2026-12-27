# Experiment: continuous following against today's, on a real hum

## Status
- `done`. 2026-12-27, hum on 14:52:15 to 15:01:17 UTC. Read from the saved logs.

## Purpose
Does `live_cancel.py --ears --continuous` leave a hum quieter at the ears than following without it?

## Method
`scripts/compare_following.py`, run by the listener, main at 8e26e92. `sounds/machine-hum-120Hz.wav` from the other
Mac at volume 60, main Mac at 70, phone at the left ear for the check. Runs, in order, `runs/live-ears/`
`20261227-145221-907301` (without), `-145523-715344` (with), `-145732-051963` (with), `-145935-100850` (without).

## Results
The script's figure (all tones summed):

| Run | Way | Followed | dB at the left ear |
| --- | --- | --- | --- |
| 145221 | without | as today | 3.2 (one sound stall, mended) |
| 145523 | with | continuously | 2.0 |
| 145732 | with | as today (fell back) | 3.2 |
| 145935 | without | as today | 4.5 (rounds 0.4 and 11.5; one tone found) |

Per tone in the same check, readings with the anti-tone at 70% of full or more, against off:

| Run | 102 Hz | 240 Hz | 120 Hz | 153 Hz |
| --- | --- | --- | --- | --- |
| 145221 | 4.6 | 2.9 | 1.4 | 2.2 |
| 145523 | 10.7 | 3.7 | - | -1.8 |
| 145732 | 5.9 | -0.2 | -0.3 | 0.2 |
| 145935 | 10.3 | - | - | - |

- The one on/off reading at each ear just before each check was much better at 102 Hz: mostly 7 to 25 dB
  (run 145523: left 12, right 25). So the anti-tones can cancel here; the gain did not last into the check.
- In run 145935 the anti-tone was switched off and on by the guard "the speakers were not heard as at the speaker
  test". The first round was nearly all with it off (0.4 dB), the second with it steady (11.5 dB). The check
  averages power over its whole "on" time, so such moments pull the figure down.
- The same guard kept one tone silent in runs 145221 and 145732.
- Run 145732 did not follow continuously: the microphone heard an anti-tone more than 6 times as loud as the noise.
- Phone fits were bad: 48 to 116% unexplained on every take (a good one is about 5%).
- At the phone 102 Hz was about -77 dBFS, as loud as last night's 150 Hz buzz tone and 18 to 31 dB above the pitches
  next to it. The other tones were 7 to 18 dB weaker.

## Limits
One run followed continuously, and one check each.

## Decision
`repeat`, after the check itself is made trustworthy.

## Conclusion
No answer on which way is better. The check reading 2 to 4.5 dB partly comes from the anti-tone being off or ramping
while it was read. That is not the whole of it: at full level the weaker tones still barely dropped. Why is not known.

## Next Step
Leave ramping and silenced moments out of the check (and report them), report it per tone, find why the speaker guard
trips on this hum, and why the takes fit so badly. Then repeat.
