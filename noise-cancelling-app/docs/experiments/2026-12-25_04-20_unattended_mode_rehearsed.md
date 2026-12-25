# Experiment: does the unattended series run through with nobody there? (rehearsal)

## Status
- `done`. Made-up room only: no sound, no hardware.
- Start time: 2026-12-25:04-19 UTC
- End time: 2026-12-25:04-20 UTC

## Purpose
Have [tests that need nobody](../unattended.md) ready for when the person allows sound on the Mac.

## Hypothesis
The whole series runs with no key press and ends by itself.

## Control
The plain rehearsal, which asks for Enter.

## Variable
`--one-ear`.

## Primary Metric
Runs that finish.

## Stop Condition
One series.

## Setup
The rehearsal room of `rehearsal.py`. It ignores `--mac-tone`, so the pitch runs are all alike here.

## Run Command
`python scripts/unattended_run.py --rehearse`

## Results
9 of 9 runs finished with nothing typed: three short, one with 14 checks, five more. dB at the one spot: 21
to 36 in the made-up room, which says nothing about the real one.

## Decision
- `promote`.

## Conclusion
The flow works. The phone setup, `caffeinate` and the real sound have not been run.

## Next Step
Run it on the Mac once the person has said that sound may be played.
