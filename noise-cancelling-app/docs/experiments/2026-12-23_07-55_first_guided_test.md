# Experiment: the first guided test of cancelling at both ears

## Status
- `planned`, needs a Mac, the phone and a person. Only run in the made-up room so far.
- Date: 2026-12-23.

## Purpose
Find out which of the simulator's assumptions are wrong, and keep enough to work on it afterwards.

## Hypothesis
With the head still, the anti-tones make the tones at least 10 dB quieter at both ears.

## Control
Noise speaker, desk, lid angle and seat unchanged through the run.

## Variable
Anti-tones on against off, at each ear.

## Primary Metric
Reduction in dB at the worse ear, from the phone's readings.

## Stop Condition
Stop if a speaker or the phone is not heard after checking volume and output device.

## Run Command
```bash
python scripts/prepare_phone_testbed.py
python scripts/first_run.py --source-wav hum.wav
```

See [the steps](../first-test.md).

## Expected Failure Mode
The paths measured with the phone held at an ear differ from the ears with the phone put down
(hand and head moved), so the reduction is far below the simulator's.

## Artifacts
`runs/sessions/<time>/`, listed in [first-test.md](../first-test.md#what-is-saved).

## Results
None yet.

## Next Step
Replay the session, then fix the first line of the comparison that does not agree.
