# Experiment: the quick mode as built, without a saved calibration

## Status
- `done`. Simulation and practice desk only.
- Start time: 2026-12-25:00-30 UTC
- End time: 2026-12-25:00-55 UTC. Written after the first runs.

## Purpose
Build the [quick mode](2026-12-25_00-20_quick_mode_simulated.md). That simulation used saved speaker paths
to the ears at exactly the new hum's pitch. A run saves them only at the pitches it calibrated. What works
for a pitch that was never measured, and what does moving the Mac cost?

## Hypothesis
Saved paths from a few hertz away are of little use, and aiming to silence the phone itself, from paths
measured now, does nearly as well.

## Control
`simulate_quick_mode`'s desk, rooms and reading errors; head moved 2 cm, phone 1 cm off.

## Variable
Aim: silence the phone (paths measured now) or saved ear paths, taken 0 to 20 Hz from the hum's pitch.

## Primary Metric
Median dB at each ear.

## Run Command
`python -m noise_cancelling.simulate_quick_mode`; `python -m noise_cancelling.simulate_reuse
--frequencies 100 150`; `python scripts/practice_run.py quick quick-near-only quick-far-ear-louder`.

## Results
Median dB, near ear / far ear:

| Hum | Silence the phone (no saved calibration) | Saved ear paths, same pitch | 0.5 Hz off | 2 Hz off |
| --- | --- | --- | --- | --- |
| 100 Hz | 12 / 8 | 12 / 8 | 11 / 8 | 6 / 5 |
| 150 Hz | 14 / 7 | 16 / 7 | 14 / 7 | 9 / 5 |

At 5 Hz off the saved paths give about 3 dB and make an ear louder in about a fifth of rooms or more. At 200 and
300 Hz silencing the phone gives 11 and 9 dB at the near ear and 3 and 0 dB at the far one, louder there in
32 to 47% of rooms.

Moving the Mac. The quick mode measures everything on the spot, so moving it between sessions costs nothing.
For comparison, a full calibration reused after a move (`simulate_reuse`), median dB short of a fresh one:

| Mac moved | 100 Hz | 150 Hz |
| --- | --- | --- |
| 1 cm | 0.0 | 1.8 |
| 2 cm | 0.1 | 3.4 |
| 5 cm | 0.3 | 8.3 |

Practice desk: `quick` and `quick-near-only` run to the end; `quick-far-ear-louder` stops at the far ear's
check with the anti-tones off.

## Decision
- `promote`: built as `first_run.py --quick left|right`, without loading a saved calibration.

## Conclusion
- Paths from another pitch are a poor substitute. Measuring the speakers and the noise at one spot, now, needs
  no saved calibration and costs at most 2 dB at the near ear against saved paths at the exact pitch.
- So the quick mode is one short hold beside an ear. The MacBook microphone follows from there, so the phone
  can be put away. A noise source that moves needs the hold again: the phone is not listening live.
- Above 150 Hz it needs `--near-only`, and then stops only if the far ear gets more than 3 dB louder.

## Next Step
After milestone 1, try it on the Mac with a 100 to 150 Hz tone. A phone that listens live, as suggested, would
follow a moving noise; it needs readings from the phone many times a second, which the app cannot do now.
