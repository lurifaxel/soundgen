# Experiment: LG 180 Hz replay family benchmark dry run

## Status
- `done`
- Start time: 2026-06-24 13:31 UTC
- End time: 2026-06-24 13:31 UTC

## Purpose
Validate the replay-family benchmark wrapper without launching hardware.

## Hypothesis
If the wrapper can select the strongest replay report in dry-run mode, it can print the benchmark command that would use that family.

## Control
The replay-family benchmark wrapper in live mode.

## Variable
Run the wrapper with `--dry-run` over the current `phone_predictive_180hz` replay family root.

## Primary Metric
Whether the wrapper selects the strongest replay report and prints the benchmark command with the selected replay settings.

## Stop Condition
Stop after one wrapper invocation and one result review.

## Setup
- Device(s): Mac simulation only
- Signal type: saved LG `180 Hz` replay reports
- Control path: `scripts/run_lg_180hz_replay_family_benchmark.py`
- Important parameters: selected replay report, dry-run mode
- Hardware check: not required

## Run Command
`./.venv/bin/python scripts/run_lg_180hz_replay_family_benchmark.py --replay-root runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/lg_180hz_replay_family_benchmark_dryrun --repeats 1 --dry-run`

## Results
- The wrapper selected `runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay_matrix/replay_report.json`.
- The wrapper printed the benchmark command that would launch the hold-margin benchmark with the selected replay settings.

## Conclusion
- The replay-family benchmark bridge is ready for a real hardware run once the bench is available.
