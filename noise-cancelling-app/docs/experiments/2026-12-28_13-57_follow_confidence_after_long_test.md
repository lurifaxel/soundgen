# Experiment: confidence after a long speaker test

## Status
Done. Started 13:57 UTC on 2026-12-28.

## Purpose
Explain the steady tone's command dropping after a long secondary speaker test.

## Hypothesis
Rejected phase updates still grow variance. Normal readings can then mark the tone lost.

## Control
The legacy observer predicts variance before checking the phase gate.

## Variable
The corrected observer checks the phase gate before predicting variance.
The ordinary microphone tracker and speaker limits remain unchanged.

## Primary Metric
Established command magnitude and lost state after the secondary test.

## Stop Condition
Stop on a controller stop or replay failure.

## Setup
Simulated Mac only. The source is steady 120 Hz, with a second 107.106 Hz tone.
Speaker delay is 0.94 seconds, and path magnitude is approximately 0.055.
The secondary test is forced to three rounds and finishes at 41.7 seconds.
The hardware report is `runs/always-on/20261228-135558-669301/report.json`.
No hardware or setup command was used for this simulation.

## Run Command
`OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m scripts.simulate_long_test_confidence`

## Artifacts
`scripts/simulate_long_test_confidence.py` reproduces the comparison.
The legacy observer retains the original prediction order.

## Results
The hardware report showed a zero command at 43.349 seconds and a lost tone.
The ideal simulation retained a 0.06 command with either observer.
A test-only 0.25 radian observation error caused all 12 phase updates to be rejected.

| Observer | Final uncertainty share | Command at 43.7 s | Lost |
| --- | ---: | ---: | --- |
| Legacy | 1.27 | 0.0000 | Yes |
| Corrected | 0.21 | 0.0600 | No |

The injected error demonstrates the failure mechanism. Hardware logs did not record rejected updates.
The actual cause of the hardware loss remains unconfirmed.

## Verification
`OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q tests/test_always_on.py::test_rejected_phase_updates_preserve_confidence_until_normal_reading`
passed. Ruff and complexipy passed for the changed files.

The full touched run of `tests/test_always_on.py` and `tests/test_always_on_live.py` passed all 25 tests.
The nine desktop rehearsal tests passed in 151 seconds. Lint reported no new findings.

## Decision
Promote the gate ordering correction for the next fixed-phone comparison.

## Next Step
Check the steady tone through a long secondary test before assessing another glide.
