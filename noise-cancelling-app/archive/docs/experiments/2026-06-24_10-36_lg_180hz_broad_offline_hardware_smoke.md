# Experiment: LG 180 Hz broad offline hardware smoke

## Status
- `failed`
- Start time: 2026-06-24 10:36 UTC
- End time: 2026-06-24 10:36 UTC

## Purpose
Check whether the broader offline winner from the full adaptive pass can improve the live LG `default` hardware smoke.

## Hypothesis
If the 96-tap offline winner is a real improvement, one hardware round should beat the current 48-tap promoted profile.

## Control
The current promoted 48-tap narrowband profile and the canonical benchmark.

## Variable
The broader offline winner returned by `tests/optimize_sim.py --mode full`.

## Primary Metric
One-round final-hold reduction versus source-only at `180 Hz`.

## Stop Condition
Stop after one hardware round or sooner if prep fails.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `scripts/run_lg_default_replay_durability_benchmark.py`
- Important parameters: broader offline winner `filter_len=96`, `step_size=0.03`, `leak=1e-5`, `output_limit=0.7`
- Hardware check: verify `adb`, phone heartbeat, and Mac audio devices before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/lg_180hz_broad_offline_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_lg_default_replay_durability_benchmark.py --replay-report runs/tmp_lg_default_replay_search_trial04/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/lg_180hz_broad_offline_hardware_smoke --repeats 1`

## Procedure
1. Prep the phone testbed.
2. Run one replay-selected hardware round with the broader offline winner.
3. Compare the candidate against source-only and canonical.

## Expected Failure Mode
The broader offline winner still misses the source-only gate, even if it improves the offline metrics.

## Artifacts
- `runs/lg_180hz_broad_offline_hardware_smoke/.../summary.json`
- `runs/lg_180hz_broad_offline_hardware_smoke/.../report.json`

## Results
- The one-round smoke completed.
- Candidate mean final-hold reduction was `-14.391240474751399 dB`.
- Canonical mean final-hold reduction was `-14.057920324975505 dB`.
- Candidate lost to canonical by `-0.3333201497758935 dB`.
- Candidate still missed the source-only gate.
- Candidate baseline-minus-final-candidate reduction was `-24.133194867340336 dB`.

## Decision
- `reject`

## Conclusion
- The broader offline winner was worse than the canonical baseline on hardware and should not replace the current live profile.

## Next Step
Keep the current 48-tap live profile and look for a different candidate family or ranking signal.

