# Experiment: which speaker setup to try next, with levels from today's runs

## Status
- `done`
- Run time: 2026-12-25 about 13:12 to 13:30 UTC. Simulation, and reading saved reports on the Mac. Nothing was
  run or played there.

## Purpose
Should the person next try the Mac's speakers or two small wired speakers beside the head, for a 400 Hz tone
and for the room's hum near 100 Hz, within the app's loudness limit?

## Hypothesis
A pair beside the head reaches 6 dB at both ears much more often than the Mac's speakers from a normal
sitting distance, as they need less output and sound less alike at the two ears.

## Control
400 made-up rooms per pitch, one steady noise from across the room, the same for every setup. Anti-tones at
most 0.06 per speaker (the app's cap), Mac volume 40.

## Variable
Mac speakers 55 or 30 cm from the head; two speakers 30 cm either side of the head; their knob 6 dB up; the
Mac sitting back at volume 75. Head still, or moved 5 cm after the measurement.

## Primary Metric
Share of runs with 6 dB or more at both ears.

## Run Command
`python -m noise_cancelling.simulate_next_try` (90 s)

## First, the model against today's runs
The paths and noise each run measured, the app's aim and cap, and then an error on every path and noise
(throwaway script). Left / right in dB:

| Run | Speaker need, times the cap | Exact readings | 15% error, median | Measured |
| --- | --- | --- | --- | --- |
| 10:35, sitting back | 2.9 | 1.4 / 11.5 | -0.1 / 9.2 | 3.8 / 3.5 |
| 10:57, up close | 1.5 | 17 / 8 | 12.7 / 6.0 | 14.7 / 5.7 |
| 11:09, up close | 0.7 | over 100 | 14.6 / 11.9 | 11.3 / 9.9 |

With 15% error it is within 4 dB on five of six ears. The sixth, the right ear at 10:35, measured 6 dB less
than predicted; that run had three stalls. Perfect readings would be far off, so the error is part of the model.
The error was fitted to these same runs, so this is not an independent check.

Levels used, in what the phone reads per unit of command at volume 40: Mac speakers 0.0153 at 400 Hz (the
four runs' paths) and 0.0047 at 100 Hz (the two holds at volume 40 of the 2026-12-24 22:05 session, fitted
again from its events). Hum at the ear 7e-4 (same session); tone 5e-4. Volume 100 gave ten times volume 40;
volume 75 is taken as 12 dB up, a guess between the two.

## Results
```
the worse ear's gain: median dB, share of runs with 6 dB at both ears, share held back by the cap

100 Hz, hum, as at the ear hold of 24 December
                               median dB  6 dB both  at the cap        moved 5 cm
Mac, sitting back                    6.6        56%        100%       6.3 /  52%
Mac, up close                       10.2        76%         94%       9.7 /  72%
pair beside head                    13.2        98%         34%      11.8 /  92%
pair, knob 6 dB up                  13.3        98%          2%      11.7 /  92%
Mac, sitting back, volume 75        11.8        87%         56%      10.7 /  84%

100 Hz, hum half as strong, as recorded
                               median dB  6 dB both  at the cap        moved 5 cm
Mac, sitting back                   11.3        85%         88%      10.5 /  80%
Mac, up close                       12.2        87%         66%      11.0 /  83%
pair beside head                    13.3        98%          2%      11.7 /  92%
pair, knob 6 dB up                  13.3        98%          0%      11.7 /  92%
Mac, sitting back, volume 75        11.3        82%         23%      10.1 /  78%

400 Hz, tone as at 10:35 and 10:57
                               median dB  6 dB both  at the cap        moved 5 cm
Mac, sitting back                    7.8        62%         52%       4.8 /  44%
Mac, up close                        9.6        68%         29%       4.9 /  42%
pair beside head                    11.6        89%          0%       6.6 /  56%
pair, knob 6 dB up                  11.6        89%          0%       6.6 /  56%
Mac, sitting back, volume 75         8.6        65%          6%       4.4 /  39%

400 Hz, tone 12 dB quieter, as at 10:45
                               median dB  6 dB both  at the cap        moved 5 cm
Mac, sitting back                    8.6        65%          6%       4.4 /  39%
Mac, up close                        9.6        69%          1%       4.7 /  41%
pair beside head                    11.6        89%          0%       6.6 /  56%
pair, knob 6 dB up                  11.6        89%          0%       6.6 /  56%
Mac, sitting back, volume 75         8.5        65%          0%       4.4 /  39%
```

## Decision
- `promote`: two wired speakers beside the head, tried on the hum first.

## Conclusion
The hypothesis holds. From a normal sitting distance the pair takes the loud hum from 56 to 98% of runs
passing and the 400 Hz tone from 62 to 89%.

What to try, best first:

1. **The room's hum with two wired speakers beside the head**: 13 dB, 98%, and 92% after a 5 cm move.
2. **Until there are speakers, the hum sitting up close to the Mac**: 10 dB, 76%. Free.
3. **The hum sitting back with `--max-volume 75`**: 12 dB, 87%. This raises the limit that protects the ears:
   a fault would be about 12 dB louder.
4. **400 Hz again, only up close or with the pair.** It suffers much more from head movement than the hum
   (5 cm: about 40% of runs pass with the Mac, 56% with the pair), and a quieter tone or a louder volume hardly
   helps.

## Next Step
`python3 scripts/live_run.py --speakers "External Headphones"` with the hum on, the speakers' knob set so
they are about as loud as the Mac's own at the same distance.

## Notes
- No run at 100 Hz has finished yet. The two tries of 2026-12-24 used test tones a third of today's and
  failed on faint readings, so the hum predictions rest on less than the 400 Hz ones.
- The pair is taken to give what the Mac's speakers give at the same distance, including their weak bass at
  100 Hz. Real small speakers may give less or more; their knob decides.
- Head turns, and speakers that distort near 100 Hz when loud, are not modelled.
