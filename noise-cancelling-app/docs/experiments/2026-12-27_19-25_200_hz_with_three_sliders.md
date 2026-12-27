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

### What the user heard
"Did not change all along the sliders. And it was a little better than before I think, but not great. Absolutely less
than half I'd say." So the reading below that the sliders were heard was wrong.

## What limits it (added 18:25 to 18:45 UTC, from the saved run and simulation)
- **Not the limit and not the range.** The anti-tone ended 17 dB under the ceiling and both sliders went end to end.
- **Likely: the dip mode's own fault.** Where the MacBook hears a hum badly, the app played the hum's timing as
  first heard and never corrected it. In a made-up room, a pitch wrong by 0.05 Hz (18 degrees a second) then makes
  every slider position come out alike, and the three slides end 1.7 dB quieter. The run logged nothing of what the
  speakers played, so that this happened here is not shown.
- **A second possibility:** the follower only takes a new setting once a trial of the speakers has passed, and a
  noisy dip can fail it again and again. The run logged nothing that would tell.
- **Two ears, one setting: not the main limit where it was measured.** In the five saved measurements at 200 and
  240 Hz, the best single setting leaves the worse ear 7 to 30 dB quieter; a setting per speaker could cancel both
  but means finding four numbers by ear, 5 to 10 dB and up to 130 degrees away from the common one. Not built. The
  ears in this run's spot were not measured.
- **Dead stretches:** the strength slider changes nothing audible while the anti-tone is some 15 dB under the hum at
  the ears, roughly its bottom third, and near the top the anti-tone alone is heard whatever the timing.

## Changed
- Where the MacBook hears the hum badly, it first listens in silence for ten seconds, takes the pitch, timing and
  level from that, and plays against it without listening. No feedback from the microphone means nothing can run
  away; the volume and anti-tone limits are unchanged.
- Each slide's answer now logs the follower's state, why it was silent, and the pitch held.

## Limits
One run, no microphone at the ears. With nothing listened to while playing, the timing can drift over minutes if the
pitch moves.

## Decision
`tune`

## Conclusion
The 200 Hz tries so far say little about the setting: it was probably not held still long enough to be judged.

## Next Step
The same again: tone at player volume 35, `quiet.py --by-ear`. Expect "Keep it quiet for ten seconds", then the
sliders. The timing slider should now change the sound clearly.
