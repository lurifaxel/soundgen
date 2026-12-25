# Experiment: how short can the plain first_run be? (practice desk)

## Status
- `done`. Simulation only.
- Start time: 2026-12-25:00-05 UTC
- End time: 2026-12-25:00-15 UTC

## Purpose
A live run takes the person's time. Aim for under 3 minutes without losing dB or completed runs.

## Hypothesis
Cancelling for 30 s before the check is longer than needed.

## Control
`python scripts/practice_run.py` at `--hold-sec 30`.

## Variable
`--hold-sec` 10 and 20.

## Primary Metric
Run seconds, true dB at each ear, scenarios that reach cancelling.

## Stop Condition
One pass of all scenarios each.

## Setup
The practice desk, seed 1. Commit `2dcceea`.

## Run Command
`python scripts/practice_run.py`, with the `--hold-sec` default changed.

## Results
Where the seconds go (`speakers-as-tonight`, 188 s at 30): setup questions 8, listening 5, speaker tests 20,
ear holds 2 × 34, cancelling before the check 37, ear checks 2 × 19, last speaker test 11.

| `--hold-sec` | `speakers-as-tonight` seconds | true dB L/R | `baseline` true dB | scenarios that cancel |
| --- | --- | --- | --- | --- |
| 30 | 188 | 13/10 | 14/14 | same 18 of 20 |
| 20 | 178 | 12/10 | 13/13 | same 18 of 20 |
| 10 | 168 | 10/8 | 11/11 | same 18 of 20 |

The true dB is an average over all the time spent cancelling, so a shorter run weighs its first seconds more.

## Decision
- `promote`: 20 s, and one setup question fewer. About 176 s on the practice desk.

## Conclusion
The ear holds are most of the rest and were left alone: a hold that fails costs more than it saves.

## Next Step
Time the morning run.
