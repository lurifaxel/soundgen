# Experiment: LG 180 Hz promoted winner hardware smoke

## Status
- `running`
- Start time: 2026-06-24 10:05 UTC
- End time: pending

## Purpose
Verify whether the promoted offline winner can improve the LG `default` one-round hardware smoke versus source-only.

## Hypothesis
If the promoted narrowband profile is a real improvement, one LG hardware round should become positive versus source-only.

## Control
The replay-selected trial 04 hardware smoke and the canonical benchmark.

## Variable
The updated narrowband profile in `src/anc_profiles.py`.

## Primary Metric
One-round final-hold reduction versus source-only at `180 Hz`.

## Stop Condition
Stop after one hardware round or sooner if prep fails.

## Setup
- Device(s): LG H870 phone, JBL Flip 5 source, MacBook Pro Speakers anti output
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `scripts/run_lg_default_replay_durability_benchmark.py`
- Important parameters: promoted offline winner `filter_len=48`, `step_size=0.02812`, `leak=1e-5`, `output_limit=1.0`
- Hardware check: verify `adb`, phone heartbeat, and Mac audio devices before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/lg_180hz_promoted_winner_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_lg_default_replay_durability_benchmark.py --replay-report runs/tmp_lg_default_replay_search_trial04/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/lg_180hz_promoted_winner_hardware_smoke --repeats 1`

## Procedure
1. Prep the phone testbed.
2. Run one replay-selected hardware round with the promoted profile.
3. Compare the candidate against source-only and canonical.

## Expected Failure Mode
The promoted profile still misses the source-only gate, even if it improves over the previous live candidate.

## Artifacts
- `runs/lg_180hz_promoted_winner_hardware_smoke/.../summary.json`
- `runs/lg_180hz_promoted_winner_hardware_smoke/.../report.json`

## Results
- The one-round smoke completed.
- Candidate mean final-hold reduction was `-14.23024386659796 dB`.
- Canonical mean final-hold reduction was `-14.74788415307389 dB`.
- Candidate beat canonical by `0.5176402864759311 dB`.
- Candidate still missed the source-only gate.
- Candidate baseline-minus-final-candidate reduction was `-21.977905841843075 dB`.

## Decision
- `reject`

## Conclusion
- The promoted offline winner is better than the replay smoke candidate, but still not good enough on hardware.

## Next Step
- Run another offline screen around the new best config, then try hardware again only if that screen improves source-only behavior.
