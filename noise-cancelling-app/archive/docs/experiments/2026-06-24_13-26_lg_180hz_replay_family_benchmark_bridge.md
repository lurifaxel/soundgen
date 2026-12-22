# Experiment: LG 180 Hz replay family benchmark bridge

## Status
- `done`
- Start time: 2026-06-24 13:26 UTC
- End time: 2026-06-24 13:26 UTC

## Purpose
Bridge the replay-family selector into the LG `180 Hz` hold benchmark runner.

## Hypothesis
If the selector picks the strongest replay report, the benchmark runner can consume that report directly and preserve the selected replay settings.

## Control
The existing `run_lg_default_hold_margin_benchmark.py` runner.

## Variable
Add a wrapper that accepts replay roots or replay reports, selects one report, and passes its settings into the benchmark runner.

## Primary Metric
Whether the wrapper chooses the strongest replay report and forwards the selected replay settings into the hold benchmark command.

## Stop Condition
Stop after one wrapper implementation, one focused test file, and one verification run.

## Setup
- Device(s): Mac simulation only
- Signal type: saved LG `180 Hz` replay reports
- Control path: `scripts/`
- Important parameters: selected replay report, replay settings
- Hardware check: not required

## Run Command
`./.venv/bin/python -m pytest tests/test_run_lg_180hz_replay_family_benchmark.py`

## Results
- The wrapper selected the stronger replay report and forwarded its replay settings into the benchmark command.

## Conclusion
- The replay family can now flow into the benchmark runner without manual report picking.
