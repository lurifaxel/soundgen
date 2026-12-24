# Experiment: run the tests 4 at a time

## Status
- `done`
- Start time: 2026-12-24:22-12-00
- End time:   2026-12-24:22-37-00

Written after the first two runs; the repeats were timed with this note still unwritten. No hardware.

## Purpose
Whether `pytest -n 4` shortens the local tests enough to use, without making them flaky.

## Hypothesis
If the tests run 4 at a time, the run time falls by more than half, because three slow test files
(dry run, quiet test, session capture) are most of it and can run side by side.

## Control and variable
Same tests and cloud container (4 cores). Only the number of pytest-xdist workers changes.

## Primary Metric
Wall time of `python -m pytest`.

## Setup
- Cloud container, no audio or camera hardware. Code: `origin/main` at 921f7da (first two runs: 6c22631).
- First two runs: Python 3.13, without `libegl1`. Repeats: Python 3.12, with `libegl1 libgles2`.
- pytest 9.2.0, pytest-xdist 3.9.0.

## Run Command
`python -m pytest -q -p no:cacheprovider` (one by one, `--durations=0`), then the same with `-n 4`.

## Results
| Run | Time | Result |
|---|---|---|
| one by one | 487 s | 293 passed, 4 failed (no `libEGL.so.1`) |
| 4 at a time | 146 s | 293 passed, the same 4 failed |
| 4 at a time, repeat 1 | 148 s | 297 passed |
| 4 at a time, repeat 2 | 155 s | 297 passed |
| 4 at a time, repeat 3 | 148 s | 297 passed |

The slowest single test (the dry run of the guided run) takes 140 s, so more workers would gain little.

## Decision
- `promote`: `addopts = -n 4` in `pytest.ini`.

## Conclusion
About 8 minutes becomes about 2.5, with no flaky failure in 4 parallel runs.

## Next Step
To go lower, shorten the guided run's dry-run test.
