# Experiment: why did the tone seem to grow on the real Mac? (simulated)

## Status
- `done` for one cause; tonight's log not yet read. Cloud container, 2026-12-31, about 22:00 to 22:10 UTC. Nothing
  was played. Written afterwards.

## Purpose
In the listening run of `2026-12-31_20-32` the 150 Hz tone "seemed to grow" twice and was then left off for 98 s.

## Method (made-up Mac, a 150 Hz hum that rises to a new level at 40 s and stays)
After the runaway stop fires, everything is silenced and the hum listened to alone. Still loud: the room's own.
Gone: a strike against our tone.

## Result
| Speakers to microphone | Hum rises 1.7 times | 1.9 to 2.4 times |
|---|---|---|
| 0.18 s, before | the room's own | the room's own |
| 0.94 s (large buffer), before | **strike**, tone silenced and checked anew | the room's own |
| 0.94 s, after the fix | the room's own | the room's own |

The wait before listening was 2.5 s and the last 2 s were read. At 0.94 s our anti-tone was still in the first 0.44 s
of that, cancelling, so the hum read lower than it was. The large buffer became the default the same evening.

## Change
`live._listen_alone` waits the sound delay longer. When the stop fires and what it silences are unchanged.

## Other findings
- A made-up person moving (path changes of 30 to 60%) sets the stop off only when the setting is far from what
  cancels at the Mac (twice as much), which the kept phone-beside settings of 28 December (0.7 to 1.14) are not.
- A hum that swells and is gone within the listening still counts as a strike.

## Limits
Whether this is what happened tonight is unknown: the hum must have risen 1.6 to about 1.8 times.

## Next Step
Read the run's `report.json` (`listened alone` entries) if access is given.
