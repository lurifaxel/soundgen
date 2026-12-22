# Experiment: LG 180 Hz ranked80 hardware smoke

## Status
- `failed`
- Start time: 2026-06-24 10:58 UTC
- End time: 2026-06-24 10:58 UTC

## Purpose
Check whether the worst-case-first ranking change and the `80`-tap offline winner can improve the live LG `default` hardware smoke.

## Hypothesis
If the new ranking signal is a better proxy for live hold stability, the `80`-tap candidate should reduce the one-round final-hold loss relative to the current profile.

## Control
The current promoted `48`-tap narrowband profile and the canonical benchmark.

## Variable
The `80`-tap offline winner selected after the ranking change.

## Primary Metric
One-round final-hold reduction versus source-only at `180 Hz`.

## Stop Condition
Stop after one hardware round or sooner if prep fails.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `scripts/run_lg_default_replay_durability_benchmark.py`
- Important parameters: `filter_len=80`, `step_size=0.0375`, `leak=1e-5`, `output_limit=0.9`
- Hardware check: verify `adb`, phone heartbeat, and Mac audio devices before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/lg_180hz_ranked80_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_lg_default_replay_durability_benchmark.py --replay-report runs/tmp_lg_default_replay_search_trial04/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/lg_180hz_ranked80_hardware_smoke --repeats 1`

## Procedure
1. Prep the phone testbed.
2. Run one replay-selected hardware round with the `80`-tap profile.
3. Compare the candidate against source-only and canonical.

## Expected Failure Mode
The `80`-tap profile still misses the source-only gate, even if it improves the offline ranking signal.

## Artifacts
- `runs/lg_180hz_ranked80_hardware_smoke/.../summary.json`
- `runs/lg_180hz_ranked80_hardware_smoke/.../report.json`

## Results
- The one-round smoke completed.
- Candidate mean final-hold reduction was `-12.820792574850742 dB`.
- Canonical mean final-hold reduction was `-12.504306155639526 dB`.
- Candidate lost to canonical by `-0.31648641921121623 dB`.
- Candidate still missed the source-only gate.
- Candidate baseline-minus-final-candidate reduction was `-20.292543984877398 dB`.

## Decision
- `reject`

## Conclusion
- The ranking change found a different offline basin, but that basin still failed on hardware and should not replace the current live profile.

## Next Step
Keep the live `48`-tap profile and search for a different candidate family or a better hardware proxy.

