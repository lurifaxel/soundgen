# Experiment: how few measured head positions will do, simulated

## Status
- `done`. Simulation only: nothing was played.
- Start time: 2026-12-24:22-55 UTC
- End time:   2026-12-24:23-15 UTC

## Purpose
[Five positions](2026-12-24_22-35_following_the_head_at_2_to_10_cm.md) cost 10 phone holds. Do fewer do
nearly as well, and how often is an ear louder than with no anti-tone?

## Hypothesis
Three positions that are not in one line (6 holds) come within 1 dB of five.

## Control
`simulate_reaim`'s rooms, 100 cases, readings off by 4%, camera and stored positions off by 1.5 cm.

## Variable
Which positions are measured; also silence when the head is far outside them.

## Primary Metric
Median reduction over both ears after moves of 0, 2, 5 and 10 cm at 200 to 800 Hz.

## Run Command
A throwaway script over `simulate_reaim`'s functions, 4 frequencies at once, about 4 minutes. It is not
kept; the sets are subsets of `PLACES_M`, and the silencing rule is `solve/ear_positions.outside`.

## Results
Median dB after moving 5 / 10 cm ("seat" is where the head starts; the others are 8 cm from it):

| Measured | Holds | 200 Hz | 300 Hz | 500 Hz | 800 Hz |
| --- | --- | --- | --- | --- | --- |
| seat | 2 | 13.2 / 9.8 | 10.6 / 6.7 | 7.7 / 3.9 | 4.0 / -0.6 |
| seat, right, forward | 6 | 14.7 / 12.6 | 12.7 / 9.2 | 9.3 / 4.9 | 5.8 / 1.4 |
| left, right, forward | 6 | 15.2 / 13.1 | 13.4 / 9.6 | 10.1 / 6.1 | 7.4 / 3.8 |
| seat, left, right, forward | 8 | 15.6 / 13.0 | 13.3 / 9.4 | 10.4 / 6.1 | 7.6 / 3.7 |
| left, right, back, forward | 8 | 18.2 / 14.5 | 14.9 / 12.4 | 13.1 / 8.9 | 9.7 / 5.6 |
| all five | 10 | 18.1 / 14.6 | 15.4 / 12.0 | 13.1 / 8.5 | 10.5 / 5.5 |
| all five, 5 cm apart | 10 | 16.7 / 13.4 | 15.6 / 11.1 | 12.4 / 6.8 | 10.0 / 3.1 |

- **Louder than silence.** Rooms over 1 dB louder, four positions, 500 / 800 Hz: 2 / 11% after 10 cm,
  12 / 37% after 15 cm. With only the seat: 18 / 56% after 10 cm.
- **Silence when more than 3 cm outside the measured places** changes nothing up to 10 cm, and at 15 cm
  cuts that share to 2 / 10% (the anti-tones are then off). A 1 cm margin threw away half the gain at
  10 cm; a limit that depends on the pitch did no better.

## In the made-up room
The guided run with `--positions 4` re-aims and replays. A lost face or a head far away silences it.
With the camera off by about 2 cm at each place, both ears stayed over 6 dB quieter after a 5 cm move;
in that one room re-aiming gained at one ear and lost at the other
(`tests/test_following_head_run.py`).

## Decision
- `promote`: `--positions 4`, with silence for a lost face or a head outside. Re-aiming stays off unless asked for.

## Conclusion
The hypothesis is wrong for three positions (2 to 3 dB short of five) and four without the seat equal
five, saving one place.

## Next Step
After milestone 1: the ruler check, then `first_run.py --positions 4`.

## Notes
The silencing rule cannot see a camera that reports a wrong place. With the phone held at an ear, a
covered face would turn the anti-tones off during a check; the run says so when it happens.
