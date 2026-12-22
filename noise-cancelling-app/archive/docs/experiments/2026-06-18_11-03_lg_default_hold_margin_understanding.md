# Current Understanding: LG default-source hold-margin improvement

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 11:03 UTC`
- Scope: the LG H870 `default` source and the canonical 180 Hz 10-second hold benchmark

## What We Know
- The canonical LG benchmark is repeatable and now serves as a stable comparator.
- The benchmark reports source-only, cancellation, control, confirmation, and long-hold variance.
- The latest accepted benchmark set stayed positive on the long hold across all three runs.

## What Seems Non-Viable
- Reopening LG source selection.
- Treating the benchmark as a one-off instead of a reusable comparator.
- Changing the geometry before trying a small hold-margin improvement.

## What Still Looks Plausible
- A hold-profile change that only touches final-hold relock behavior.
- A bounded candidate benchmark that keeps the same report schema.
- A small margin gain that can be verified against the same-session canonical benchmark.

## Current Constraint
- The current blocker is margin, not benchmark stability.

## Algorithm Overview
- Run the canonical LG baseline, then compare a candidate hold profile against it with the same reporting fields.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `final-hold`: the 10-second verification window at the end of the LG benchmark.
- `relock`: the small adjustment path used when the hold starts to drift.

## Most Useful Next Experiments
- Run one candidate hold-profile wrapper with adjusted final-hold relock behavior.
- Compare the candidate against the canonical benchmark in the same session.

## What To Change
- Final-hold relock behavior only.
- Keep the LG source fixed at `default`.
- Keep the benchmark report schema intact.

## What Not To Spend Time On
- Source-mode ranking.
- Predictive hold as the default path for this geometry.
- Harness churn that does not affect hold margin.

## Evidence Links
- [2026-06-18_10-48_lg_default_acceptance_benchmark_complete.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_10-48_lg_default_acceptance_benchmark_complete.md)
- [2026-06-18_11-03_current_goal_lg_default_hold_margin_improvement.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_11-03_current_goal_lg_default_hold_margin_improvement.md)

## Notes
- The accepted benchmark is the comparator.
- The next run should be narrow and margin-focused.
