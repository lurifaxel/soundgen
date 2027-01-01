# Experiment: rehearsal of the sitting for 2027-01-01

## Status
- `done`
- Start time: 2027-01-01:09-25 UTC

## Purpose
The [one sitting](../real-tests.md) was changed before use: does `scripts/real_tests.py` still run through?

## Setup
Simulation only, no hardware and no sound: `python -m pytest tests/test_real_tests.py` with a made-up other Mac,
phone page, commands and answers.

## What changed
- The kept tone now plays for 180 s with nobody there, and counts "seemed to grow": last night's failure needs no ears.
- The hum comparison moved behind it.
- The listening run ends by itself after 240 s, beeps at 150 s for the move, and needs no key.
- A last part opens the Mac app on a 700 Hz tone for following the ears; it can be skipped.

## Results
5 of 5 passed. The made-up run shows the order of the steps and that the answers are saved. It does not show that
the app's buttons or the phone behave as the instructions say: nobody has seen those screens on a real Mac.

## Next Step
The sitting, when axel says the Macs and the Pixel are ready.
