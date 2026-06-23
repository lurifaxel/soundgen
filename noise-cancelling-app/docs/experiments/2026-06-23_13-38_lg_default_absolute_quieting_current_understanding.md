# Current Understanding: LG default iterative simulation-hardware loop

## Snapshot
- Status: `active`
- Last updated: `2026-06-23 19:52 UTC`
- Scope: LG H870 `default` source, simulation-first candidate search, replay-backed seed selection, and bounded hardware validation

## What We Know
- Deterministic phone/Mac prep succeeds.
- The JBL source is visible again and the phone heartbeat is healthy.
- The latest offline replay pass selected `raw_window_sec=0.2`, `min_confidence_db=0.25`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1`.
- That replay cell replayed `6 / 6` updates with `0` mismatches and ranked best by durability.
- A second replay pass on trial-05 selected the same cell and ranked it lower.
- The latest five-round hardware benchmark used that replay-selected seed.
- The candidate mean final-hold reduction was `0.721 dB`.
- The canonical mean final-hold reduction was `0.195 dB`.
- The candidate beat canonical by `0.527 dB`, which clears the canonical guardrail.
- The candidate reached `4 / 5` positive final-hold rounds.
- The candidate mean absolute source-only reduction stayed below the target at `-4.309 dB`.
- The benchmark result is better than canonical and more durable than the prior live seed, but it still misses the absolute target.
- The quick offline probe now includes phone-validation and no-signal slices before shortlist ranking.
- The quick mode now spread-samples the grid and fully validates the shortlist.
- The latest quick pass produced a candidate that passed the offline gate.
- The current blocker has shifted toward hardware confirmation of the offline winner.

## What Seems Non-Viable
- Treating canonical-relative improvement as enough proof of absolute quieting.
- Promoting the current replay-selected family as a final answer.
- Repeating the same family without new offline evidence.
- Switching to trial-05 as a stronger family.
- Relying on the quick screen as the main offline decision point.

## What Still Looks Plausible
- A different offline seed that improves absolute source-only quieting and still stays durable.
- A replay pass that optimizes for absolute baseline reduction, not only candidate-vs-canonical delta.
- Another bounded hardware validation if the offline winner does not hold live.
- A broader simulation search that ranks against phone-like and safety slices before hardware.
- The current offline winner is strong enough to justify the next hardware benchmark.

## Current Constraint
- Candidate quality is now good enough for a hardware check; the blocker is whether it holds in live conditions.

## Algorithm Overview
- Use simulation or replay to rank controller seeds first.
- Promote one durable seed to one bounded five-round hardware benchmark.
- Compare against canonical, but require the absolute baseline metric to clear the target.
- Feed the best live result back into the next offline pass.

## Domain Terms
- `default` source: the LG H870 source profile.
- canonical: the baseline control variant used for comparison.
- source-only baseline: the control window without candidate cancellation.
- final-hold reduction: the RMS reduction measured in the hold stage.
- quick probe: the bounded offline screen used before shortlist ranking.

## Most Useful Next Experiments
- Search offline for a seed with better absolute baseline reduction.
- Broaden the offline search so it does not only inspect the front of the grid.
- Re-rank candidate families by absolute baseline reduction, durability, and saturation together.
- Stop repeating the same family unless replay can improve its absolute score.

## What To Change
- Tighten the replay ranking around absolute source-only reduction.
- Keep replay durability and stale-telemetry checks in the selector.
- Improve the offline search order or sampling so quick passes cover the useful space.
- Use the current offline winner for the next bounded hardware benchmark.
- Avoid expanding hardware repetitions until a new live result justifies it.

## What Not To Spend Time On
- Device-prep debugging.
- Repeating the current family in hope of average drift.
- Accepting a candidate that only beats canonical while staying weak against baseline.
- Treating the current quick probe as sufficient evidence on its own.

## Evidence Links
- [Offline replay pass](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_12-22_lg_default_absolute_quieting_seed_search_pass.md>)
- [Latest benchmark note](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_13-42_lg_default_replay_durability_benchmark_trial04.md>)
- [Benchmark summary](</Users/axel/Dev/soundgen/noise-cancelling-app/runs/tmp_lg_default_replay_search_trial04_benchmark/20260623-134241_lg_default_hold_margin_benchmark/summary.json>)
- [Earlier blocker note](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_11-10_lg_default_absolute_quieting_hardware_blocker.md>)

## Notes
- The latest hardware run is useful because it separates "better than canonical" from "actually quiet."
- The main blocker is still candidate quality, not setup.
- The current loop blocker is live confirmation of the new offline winner.
