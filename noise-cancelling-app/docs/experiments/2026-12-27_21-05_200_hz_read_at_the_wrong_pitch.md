# Experiment: 200 Hz by ear, after listening 10 seconds

## Status
- `done`. 2026-12-27, about 19:59 to 20:01 UTC. Run by the user; read from the saved run.

## Purpose
Try 200 Hz again with the newest by-ear mode, which listens 10 s before the sliders and holds the pitch.

## Method
200 Hz from the other Mac at volume 35. `quiet.py --by-ear`, main at ac494d9.
Run `runs/user/20261227-195848-717821`. An attempt 2 s after the tone started had stopped with "no steady tone".

## Results
The user: "Sliders didn't work well, worked better without than with cancelling I think".

- **The pitch was read wrong:** 199.971 Hz. Earlier runs on the same tone read 200.008 to 200.010. An error of
  0.037 Hz turns the anti-tone by 13 degrees each second.
- The pitch correction found nothing to change (0.00003 Hz, the same value at every answer).
- The tone reached the MacBook at -67 dBFS.
- Sliders, against the Mac's own null: start +15.0 dB and +75 degrees; strength +7.6, timing +84, strength +6.9,
  timing +94 (searched end to end), strength +7.2 dB. The anti-tone ended 18 dB under the ceiling.
- Five off and on pairs.

## Limits
The anti-tone's phase over time is not saved, so the turning is worked out from the pitch read, not seen. One run.

## Decision
`tune`

## Conclusion
A wrong pitch on a faint tone is the likely reason no setting stayed right.

## Next Step
Refine the pitch for longer when the tone is faint and keep checking it, and save the followed phase each second.

## Checked afterwards (20:10 to 20:25 UTC, the saved run)

The wrong pitch is **not confirmed**, so the reading and conclusion above are too sure.

- The ten seconds of silence measure the pitch on their own, after the speaker test, and came within 0.00003 Hz of
  199.971. An error of 0.037 Hz would have shown as 2.4 rad of turning across them.
- "The same value at every answer" is by design: with a faint tone nothing was listened to after those ten seconds.
- Why this run read 199.971 and earlier ones 200.009 is not known.
- What the sliders did: the strength ended at +7 dB against the Mac's own null, as in the 18:23 run (+8.6 dB). The
  saved ear measurements at 200 Hz put the best setting at +15.5 to +22 dB, where +7 dB cancels at most about 3 dB.
  Whether the ears now want something else than then cannot be read from this run.

**Changed:** between two sliders the app now listens in silence for a few seconds, logs how far the hum had slipped
from where it was taken to be (`checked`), and takes pitch and timing from all the silences. The followed phase is
logged every second (`followed`). Tried in simulation only.

**Next:** measure 200 Hz once at both ears with the phone. It says where the best setting is now, and for each ear.
