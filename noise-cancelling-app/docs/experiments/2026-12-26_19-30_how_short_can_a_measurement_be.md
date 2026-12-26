# Experiment: can an ear be measured in less than 5 s?

## Status
- `done`. 2026-12-26. Offline, from `runs/ears-tests/20261226-191145-286752` and `-191300-152627` (the 22 s holds),
  and the simulated room. No new sound.

## Method
- Slices of consecutive readings (0.7 s each) solved with the clocks' drift already known, here from the whole
  hold; each scored against the whole hold, cautious aim.
- For probe tones off the noise's pitch (both speakers and the noise at once): how much the simulated paths,
  taken against the MacBook microphone, change over a few hertz.

## Results
| Hold | predicted dB, median / worst tenth (two recordings) |
| --- | --- |
| 2.1 s (3 readings) | 27 / 10 and 17 / 8 |
| 2.8 s (4) | 28 / 12 and 25 / 19 |
| 4.3 s (6) | 29 / 25 and 27 / 23 |
| 6.4 s (9) | 31 / 28 and 31 / 25 |

The earlier "1 to 2 s cannot be solved" (19:11 note) was with the drift unknown. On the air these Macs reach 14 to
17 dB, so 3 s should lose little or nothing.

Probes off pitch: path error for speakers against both ears, simulated room of 4 x 3.5 x 2.5 m.

| Echo time | read 1 Hz away | the mean of 2 Hz below and above |
| --- | --- | --- |
| 0.15 s | 5% | 3% |
| 0.3 s | 59% | 43% |
| 0.5 s | 64% | 60% |

## Limits
One spot, one pitch, the phone still; slices scored against the hold they come from. The drift must come from an
earlier, longer measurement. Real rooms near the speakers may be drier than the simulated one: not measured.

## Decision
- Keep the noise's own pitch and take turns. Probes off pitch are not reliable enough to build on.
- The sweep settles 0.3 s instead of 0.8 and moves for two rounds instead of three: about 25 s an ear.

## Next Step
On the Macs: a sweep's misfit with the shorter settling; holds of 3 and 4 readings with the drift kept from an
earlier one; and paths at 148, 150 and 152 Hz with the phone still, to check the simulation. About 1 s an ear
would need the phone's raw sound instead of its 0.4 s readings.
