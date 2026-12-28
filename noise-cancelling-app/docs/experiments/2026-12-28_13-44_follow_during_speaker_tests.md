# Experiment: follow during speaker tests

## Status
Done. Started 13:44 UTC on 2026-12-28.

## Purpose
Test whether following established tones during a secondary speaker test prevents late glide loss.

## Hypothesis
A frozen command loses timing during a long test. Gated phase updates preserve the established tone's level.

## Control
The original full test keeps the playing commands fixed until it finishes.

## Variable
The production path refreshes established tones between test turns.
It accepts phase changes within the existing pitch-step limit and keeps the previous level.

## Primary Metric
Late four-second residual in the 110 to 130 Hz band.

## Stop Condition
Stop on a controller stop or replay failure.

## Setup
Simulated Mac only. The source is 120 Hz, with steady, 0.2 Hz/min glide and 90-degree swing cases.
A 93 Hz tone starts at 9 seconds. The secondary test is forced to two rounds.
Speaker delay is 0.94 seconds. The existing growth guard and speaker limits remain unchanged.
Starting commit was `ad3d9f24dcd021e6d5a0153bec14805cc7c3ecaf`. No hardware or setup command.

## Run Command
`OPENBLAS_NUM_THREADS=1 nice -n 10 ./.venv/bin/python -m scripts.simulate_glide_follow_tests`

## Artifacts
`scripts/simulate_glide_follow_tests.py` reproduces the comparison.
The control explicitly restores the frozen full-test method.

## Results
The secondary test ran from 24.85 to 37.90 seconds, with two rounds.
The swing test ran from 24.70 to 37.75 seconds.

| Source | Late band control | Late band production | Worst full control | Worst full production |
| --- | ---: | ---: | ---: | ---: |
| Steady | -10.49 dB | -10.49 dB | +1.39 dB | +1.39 dB |
| Glide | -3.31 dB | -6.69 dB | +1.95 dB | +1.78 dB |
| Swing | +0.69 dB | -0.44 dB | +5.00 dB | +5.00 dB |

Full-output scores include the 93 Hz speaker probe. No controller stopped.

## Production Verification
`OPENBLAS_NUM_THREADS=1 ./.venv/bin/python -m pytest -q tests/test_always_on_live.py::test_a_long_secondary_test_keeps_following_the_glide`
passed. The regression compares the original and updated production paths.
Ruff and complexipy passed for the changed files.

## Decision
Promote the gated update for the next fixed-phone comparison.

## Conclusion
The production path improves the modeled late glide without worsening the steady or worst swing scores.
The timing swing can still amplify noise. Hardware causality and safety remain unverified.

## Next Step
Repeat the fixed-phone steady and glide comparison after touched tests and rehearsal pass.
