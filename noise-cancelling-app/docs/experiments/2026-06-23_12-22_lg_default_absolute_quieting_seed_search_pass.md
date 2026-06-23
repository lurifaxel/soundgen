# Experiment: LG default absolute quieting seed search pass

## Status
- `done`
- Start time: 2026-06-23 12:22 UTC
- End time:   2026-06-23 13:42 UTC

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
- `runs/tmp_lg_default_replay_search_trial04/replay_report.json`

## Results
- The stronger historical trial-04 loose family produced the best replay-durable cell.
- The selected cell was `raw_window_sec=0.2`, `min_confidence_db=0.25`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1`.
- Replay rank preferred that cell with a durability score of `7.39`.
- The replay-selected cell replayed `6 / 6` updates with `0` mismatches.
- The replay-selected cell still only predicted `2.395 dB` raw capture RMS reduction, below the `3.0 dB` offline threshold.
- The offline search space now has a better seed, but it is still not strong enough to claim the objective.
- The trial-05 family did not improve on that frontier.

## Decision
- `promote`

## Conclusion
The next useful work is hardware validation of the replay-selected trial-04 seed.

## Next Step
Validate the selected trial-04 durable seed on hardware.

## Notes
The exact active goal file now uses the `current_goal` filename form.
