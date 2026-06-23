# Experiment: LG default absolute quieting seed search pass

## Status
- `running`
- Start time: 2026-06-23 12:22 UTC
- End time:   -

## Purpose
Find a replay-backed LG `default` seed that can preserve a real absolute source-only quieting gain.

## Hypothesis
If the replay selector can avoid stale-telemetry collapse, then the best source-only loose-family candidate will remain durable enough to justify hardware validation.

## Control
- The saved LG `default` hold benchmark and replay artifacts already in `runs/`.

## Variable
- Offline replay ranking and durability checks over the saved LG candidates.

## Primary Metric
- Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
- Stop after one offline selection pass unless a clearly better seed appears.

## Setup
- Device(s): none, offline only
- Signal type: saved LG `default` hold benchmark reports
- Control path: `scripts/replay_phone_140hz_controller.py`
- Important parameters: summary-backed replay reports, stale-telemetry behavior, and the absolute source-only reduction metric

## Setup Command
None.

## Run Command
None yet.

## Procedure
1. Inspect the saved LG benchmark summaries.
2. Rank the absolute source-only candidates.
3. Check whether any replay cell improves durability without collapsing to stale telemetry.
4. Update the goal and blocker notes with the best available seed or the lack of one.

## Expected Failure Mode
The loose family remains the best absolute seed, but replay still collapses on stale telemetry.

## Artifacts
- `runs/lg_default_replay_durability_benchmark/20260623-113729_lg_default_hold_margin_benchmark/summary.json`
- `runs/lg_default_hold_margin_benchmark_retest/20260623-115023_lg_default_hold_margin_benchmark/summary.json`
- `runs/tmp_replay_check_lg_default_loose_r1/replay_report.json`

## Results
- The only current summaries exposing the absolute metric still show weak live performance.
- The best saved absolute seed remains the loose-family round 1 result, but it still collapses in replay.
- The latest replay report keeps the same top cell on `update clipping` and still freezes on `low_confidence`.
- No stronger offline seed surfaced from the existing replay matrix.
- The replay score now includes paired source-only reduction, but that did not change the selected cell.
- The current offline search space is therefore still too narrow to produce a new durable seed.

## Decision
- `running`

## Conclusion
The next useful work is a wider offline search, not another immediate hardware pass.

## Next Step
Look for a replay cell that preserves absolute source-only reduction without stale-telemetry collapse.

## Notes
The exact active goal file now uses the `current_goal` filename form.
