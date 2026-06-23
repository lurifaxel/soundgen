# Experiment: LG default replay durability benchmark attempt

## Status
- `failed`
- Start time: 2026-06-23 12:42 UTC
- End time: 2026-06-23 12:43 UTC

## Purpose
Validate the replay-selected LG `default` durable cell on hardware with a bounded five-round benchmark.

## Hypothesis
If the replay-selected cell is actually durable, then the five-round LG benchmark will preserve the absolute source-only reduction on hardware.

## Control
Canonical LG hold benchmark with the same source and anti-noise pair.

## Variable
Replay-selected durable candidate settings from `runs/tmp_replay_check_lg_default_loose_r1_v9/replay_report.json`.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop immediately if the source device is not visible, the prep fails, or the benchmark cannot start.

## Setup
- Device(s): LG H870 phone, MacBook Pro Speakers anti-noise, JBL Flip 5 source expected
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `http://127.0.0.1:8765` with `adb reverse`
- Important parameters: replay-selected `min_confidence_db=3.0`, `min_stability_score=0.25`, `complex_gain=0.75`, `raw_window_sec=0.2`
- Source settings: JBL Flip 5 expected, but not visible in the current audio device list
- Anti-noise settings: MacBook Pro Speakers at volume `100` during prep, benchmark default `70`
- Commit hash: not recorded
- Hardware check: prep succeeded, but `src/noise_canceller.py --list-devices` did not show JBL Flip 5

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --run-dir runs/tmp_lg_default_replay_durability_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_lg_default_replay_durability_benchmark.py --replay-report runs/tmp_replay_check_lg_default_loose_r1_v9/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/tmp_lg_default_replay_durability_benchmark --repeats 5`

## Procedure
1. Prep the Mac and phone testbed.
2. Run the replay-selected five-round benchmark.
3. Compare candidate and canonical final-hold reduction means.

## Expected Failure Mode
The source device is not visible to the Mac, so the benchmark cannot start.

## Artifacts
- `runs/tmp_lg_default_replay_durability_prep/20260623-124238_phone_testbed_setup/setup_report.json`
- `runs/tmp_replay_check_lg_default_loose_r1_v9/replay_report.json`

## Results
- Prep succeeded and the phone heartbeat was healthy.
- The benchmark ran all five rounds.
- Five-round mean candidate final-hold reduction was `0.332 dB`.
- Five-round mean canonical final-hold reduction was `0.0028 dB`.
- Candidate beat canonical by `0.329 dB`, which missed the `0.5 dB` guardrail.
- The candidate did not reach the `2.0 dB` live target.
- No candidate round produced a positive absolute source-only baseline reduction.
- `system_profiler SPBluetoothDataType` showed `JBL Flip 5` paired at `E8:D0:3C:BB:25:8E`, and it was reconnected before the benchmark.

## Decision
- `failed`

## Conclusion
The replay-selected candidate is validated enough to rule out a major regression, but it is still short of the guardrail and target.

## Next Step
Restore the JBL source visibility or switch the experiment pair intentionally, then rerun the benchmark.

## Notes
The phone path is ready. The current blocker is the source output device, not the phone setup.
