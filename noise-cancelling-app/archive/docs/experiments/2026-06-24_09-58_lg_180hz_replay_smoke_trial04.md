# Experiment: LG 180 Hz replay smoke trial 04

## Status
- `running`
- Start time: 2026-06-24 09:58 UTC
- End time: pending

## Purpose
Check whether the replay-selected trial 04 LG `default` candidate can still beat source-only reduction on one hardware round.

## Hypothesis
If the replay-selected candidate is durable enough, one hardware round should stay positive versus source-only and justify a five-round benchmark.

## Control
The current LG `default` replay frontier and the canonical benchmark.

## Variable
Replay-selected settings from `runs/tmp_lg_default_replay_search_trial04/replay_report.json`.

## Primary Metric
One-round final-hold reduction versus source-only at `180 Hz`.

## Stop Condition
Stop after one hardware round or sooner if prep fails.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `scripts/run_lg_default_replay_durability_benchmark.py`
- Important parameters: replay-selected `raw_window_sec=0.2`, `min_confidence_db=0.25`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1`
- Hardware check: verify `adb`, phone heartbeat, and Mac audio devices before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/lg_180hz_replay_smoke_trial04_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_lg_default_replay_durability_benchmark.py --replay-report runs/tmp_lg_default_replay_search_trial04/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/lg_180hz_replay_smoke_trial04 --repeats 1`

## Procedure
1. Prep the phone testbed.
2. Run one replay-selected hardware round.
3. Compare the candidate against source-only and canonical.

## Expected Failure Mode
The candidate remains below the source-only target or fails to improve on canonical enough to justify promotion.

## Artifacts
- `runs/lg_180hz_replay_smoke_trial04/.../summary.json`
- `runs/lg_180hz_replay_smoke_trial04/.../report.json`

## Results
- The replay-selected one-round smoke completed.
- The candidate did not beat source-only reduction.
- Candidate mean final-hold reduction was `-13.356654885655807 dB`.
- Canonical mean final-hold reduction was `-13.840676821574284 dB`.
- Candidate beat canonical by `0.4840219359184772 dB`, but that did not clear the source-only gate.
- The candidate also failed the one-round source-only smoke gate.

## Decision
- `reject`

## Conclusion
- Trial 04 is not strong enough for hardware promotion under the fast-loop rules.

## Next Step
- Search offline for a candidate with positive source-only evidence, then re-run a one-round smoke.
