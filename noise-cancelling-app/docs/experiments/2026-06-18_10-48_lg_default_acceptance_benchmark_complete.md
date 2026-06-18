# Current Understanding: LG default-source acceptance benchmark complete

## Snapshot
- Status: `completed`
- Last updated: `2026-06-18 10:48 UTC`
- Scope: the LG H870 `default` source benchmark built on the canonical interleaved cancellation path

## What We Know
- The canonical LG wrapper is now wrapped by a repeatable benchmark command.
- The aggregate benchmark report includes source-only, cancellation, control, confirmation, and long-hold variance.
- The configured three-run set produced positive long-hold reduction in every run.
- Aggregate long-hold reduction stayed positive across the benchmark run set.
- The benchmark is grounded in the same `default` LG source and the same interleaved 10-second hold path.

## What Seems Non-Viable
- Treating the benchmark as a one-off confirmation rather than a repeatable run set.
- Returning to predictive hold for this geometry as the default path.
- Using the batch sweep as the canonical comparator.

## What Still Looks Plausible
- Reusing the benchmark wrapper as the next acceptance gate for future algorithm changes.
- Tightening the hold further later if a future geometry needs more margin.
- Keeping the LG `default` path as the current repeatable cancellation benchmark.

## Current Constraint
- The reports still show variance, but it is tracked and does not block the benchmark.

## Algorithm Overview
- Prep the LG testbed, enable the mic meter on `default`, run the canonical interleaved quiet-spot baseline multiple times, and aggregate the long-hold results.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `source-only`: the non-cancelled baseline.
- `cancellation`: the anti-tone condition.
- `control`: the interleaved source-only comparison during the hold.

## Most Useful Next Experiments
- Reuse the benchmark as the acceptance gate for future algorithm work.
- Keep the source fixed at `default` unless a later run proves otherwise.

## What To Change
- Keep the LG mic source pinned to `default`.
- Preserve the phone marker and heartbeat checks in the prep path.
- Keep the aggregate variance metrics visible in the benchmark summary.

## What Not To Spend Time On
- Reopening the LG source-mode ranking question.
- More capture-path debugging unless `default` regresses again.
- Predictive hold for this geometry unless a later run shows it is strictly better.

## Evidence Links
- [2026-06-18_10-39_current_goal_lg_default_acceptance_benchmark.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_10-39_current_goal_lg_default_acceptance_benchmark.md)
- [runs/lg_default_acceptance_benchmark/20260618-104139_lg_default_acceptance_benchmark/summary.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_acceptance_benchmark/20260618-104139_lg_default_acceptance_benchmark/summary.json)
- [scripts/run_lg_default_acceptance_benchmark.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_lg_default_acceptance_benchmark.py)
- [scripts/run_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_lg_default_source_cancellation_baseline.py)

## Notes
- The main blocker has been cleared: the benchmark run set stayed positive on the long hold.
- The remaining variance is informational and tracked by the aggregate report.
