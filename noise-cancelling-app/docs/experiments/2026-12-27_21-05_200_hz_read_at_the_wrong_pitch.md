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
