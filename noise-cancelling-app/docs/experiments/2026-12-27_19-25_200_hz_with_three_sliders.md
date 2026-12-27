# Experiment: 200 Hz again, with a higher start and three sliders

## Status
- `done`. 2026-12-27, 18:23 to 18:25 UTC. Run by the user; read from the saved run.

## Purpose
[Earlier at 200 Hz](2026-12-27_19-10_200_hz_in_a_dip.md) the tone was faint at the MacBook and no slider setting made
a difference. Does the changed slider reach far enough?

## Method
200 Hz from the other Mac at volume 35. `quiet.py --by-ear`, main at 867077a, the Mac in its usual place.
Run `runs/user/20261227-182252-625496`.

## Results
The tone reached the MacBook's microphone at -67 dBFS, and the app said it hears this hum badly there.

| Setting, against the Mac's own null | Seconds for the slide | Level | Timing |
| --- | --- | --- | --- |
| start | | +15.0 dB | +75 degrees |
| slide 1, strength | 52 | +8.3 dB | +75 degrees |
| slide 2, timing | 38 | +8.3 dB | +145 degrees |
| slide 3, strength | 19 | +8.6 dB | +145 degrees |

- The anti-tone ended at 0.0088 of full scale, 17 dB under the ceiling.
- Saved after 111 s, then off and on twice. No stalls.

## Limits
No words from the user yet and no microphone at the ears.

## Decision
`tune`

## Conclusion
The sliders reached settings well away from the start, and the two strength slides agreed to 0.3 dB, which suggests
they could be heard this time. How quiet it got is not known.

## Next Step
Ask what was heard.
