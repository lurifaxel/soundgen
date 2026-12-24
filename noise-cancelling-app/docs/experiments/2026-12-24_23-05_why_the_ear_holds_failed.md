# Experiment: why the ear holds of tonight's runs failed, and would stronger test tones pass?

## Status
- `done`. Replay of saved readings and a small simulation. Nothing was played.
- Start time: 2026-12-24:22-50 UTC
- End time: 2026-12-24:23-20 UTC

## Purpose
The [first](2026-12-24_22-05_first_room_hum_run.md) and [second](2026-12-24_22-36_second_room_hum_run.md)
hum runs never got past the ear holds. Find what made the readings unsteady, at volume 40 and 75.

## Hypothesis
The speakers add so little at the ear, at test level 0.02, that ordinary scatter in the readings is a large
share of it.

## Control
The saved holds, fitted with the app's own `measure_ear`.

## Variable
Test tone level: 0.02 (as run), 0.04 and 0.06 (the most an anti-tone may play).

## Primary Metric
Share of holds that pass the 30% limit on unexplained readings.

## Stop Condition
One pass.

## Setup
- Saved readings of sessions `20261224-223651-004291` and `20261224-220521-618203`, from
  `python -m noise_cancelling.first_run.holds <folders> --dump`.
- Simulation: 1,000 holds per case. Hum 400 millionths at the MacBook and 640 at the phone, wandering;
  speaker to MacBook 0.027 and 0.022 per unit; speaker to ear 0.006, 0.01 or 0.015; the speakers' sound
  differing by 2% or 5% from window to window.
- Commit hash: `37aec91`

## Run Command
The throwaway scripts were not kept. The numbers above and `measure_ear` are enough to redo it.

## Results
In the saved holds, after fitting, 17 to 78 millionths stay unexplained at volume 40, against about 200 that
a 0.02 test tone adds at the ear.

| Speaker to ear | Window-to-window difference | 0.02 passes | 0.04 | 0.06 |
| --- | --- | --- | --- | --- |
| 0.006 | 2% | 59% | 98% | 100% |
| 0.006 | 5% | 43% | 75% | 84% |
| 0.01 | 5% | 89% | 98% | 99% |

At volume 75 the MacBook microphone hears its own speakers about five times louder than the hum, so a few
percent of change in that sound swamps the hum it is there to follow.

The two "passes" at volume 100 in the first run used a speaker test made at volume 40. Their ear paths
(0.25) were wrong: the fit stays steady when the speaker test is wrong, but the answer does not.

## Decision
- `promote`: test tones at 0.06 by default. Keep the volume at 40. The louder-speakers check now plays half
  as loud, so nothing plays above 0.06.

## Conclusion
The test tones were too faint for this hum. This is not proven on hardware: the next run shows it.

On the hum itself: if the estimated speaker-to-ear paths are right (sum about 0.016 at volume 40), cancelling
all of it needs about two thirds of the anti-tone limit, so 6 dB is within reach on paper. The estimates are
rough (20 to 50% off in the simulation). An ear that hears the speakers weakly gets only 1 to 4 dB in the
practice runs.

## Next Step
`python scripts/first_run.py --no-camera --debug --max-tones 1`
