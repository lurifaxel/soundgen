# Current Understanding: LG default absolute quieting seed search

## Snapshot
- Status: `active`
- Last updated: `2026-06-23 13:38 UTC`
- Scope: LG H870 `default` source, the canonical 180 Hz hold benchmark, replay-backed seed selection, and live absolute quieting validation

## What We Know
- Deterministic phone/Mac prep succeeds.
- The JBL source is visible again and the phone heartbeat is healthy.
- The latest five-round hardware benchmark used the replay-selected candidate with `min_confidence_db=3.0`, `min_stability_score=0.0`, `complex_gain=0.75`, `raw_window_sec=0.2`, and `relock_rounds=1`.
- That run beat canonical on mean final-hold reduction by `2.443 dB`.
- The candidate mean absolute source-only reduction stayed below the target at `-0.474 dB`.
- The run produced `0 / 5` positive candidate final-hold rounds.
- The benchmark result is therefore better than canonical, but still not a real quieting win.

## What Seems Non-Viable
- Treating canonical-relative improvement as enough proof of absolute quieting.
- Promoting the current replay-selected family as a final answer.
- Repeating the same family without new offline evidence.

## What Still Looks Plausible
- A different offline seed that improves absolute source-only quieting and still stays durable.
- A replay pass that optimizes for absolute baseline reduction, not only candidate-vs-canonical delta.
- One more bounded hardware validation after offline ranking finds a stronger seed.

## Current Constraint
- Candidate quality is the blocker, not device visibility or prep reliability.

## Algorithm Overview
- Use summary-backed replay to rank controller seeds.
- Promote one durable seed to one bounded five-round hardware benchmark.
- Compare against canonical, but require the absolute baseline metric to clear the target.

## Domain Terms
- `default` source: the LG H870 source profile.
- canonical: the baseline control variant used for comparison.
- source-only baseline: the control window without candidate cancellation.
- final-hold reduction: the RMS reduction measured in the hold stage.

## Most Useful Next Experiments
- Search offline for a seed with better absolute baseline reduction.
- Re-rank candidate families by absolute baseline reduction and durability together.
- Validate hardware only once the offline selector finds a stronger seed.

## What To Change
- Tighten the replay ranking around absolute source-only reduction.
- Keep replay durability and stale-telemetry checks in the selector.
- Avoid expanding hardware repetitions until a better offline seed exists.

## What Not To Spend Time On
- Device-prep debugging.
- Repeating the current family in hope of average drift.
- Accepting a candidate that only beats canonical while staying weak against baseline.

## Evidence Links
- [Latest benchmark note](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_13-27_lg_default_hold_margin_benchmark_candidate_r1_conf3_stab0.md>)
- [Benchmark summary](</Users/axel/Dev/soundgen/noise-cancelling-app/runs/tmp_lg_default_hold_margin_benchmark_candidate_r1_conf3_stab0/20260623-132737_lg_default_hold_margin_benchmark/summary.json>)
- [Earlier blocker note](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_11-10_lg_default_absolute_quieting_hardware_blocker.md>)

## Notes
- The latest hardware run is useful because it separates "better than canonical" from "actually quiet."
- The main blocker is candidate quality, not setup.
