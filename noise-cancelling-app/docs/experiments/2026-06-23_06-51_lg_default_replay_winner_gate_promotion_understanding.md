# Current Understanding: LG default-source replay-winner gate promotion

## Snapshot
- Status: `active`
- Last updated: `2026-06-23 06:51 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz 10-second hold, and replay-backed stabilization promotion

## What We Know
- The canonical LG benchmark is still a usable comparator.
- The earlier `predictive-loose` candidate had the best aggregate gain, but it was not stable enough to trust.
- The blanket transition smoother made the live hold worse on the next 3-round benchmark.
- The latest live candidate result was `0 / 3` positive rounds and `-1.6263051969678604 dB` candidate-minus-canonical mean final-hold delta.
- Offline replay on the latest predictive 180 Hz raw capture ranked `complex-step normalization` and `fallback/relock logic` best at `13.127962500872684 dB`.
- `confidence gating` and `update clipping` also improved the replayed residual.
- The live tracker now only blends transitions during steady holds, not on every candidate update.

## What Seems Non-Viable
- Snapping the live anti-tone to every candidate update.
- Using a blanket low-pass blend as the default final-hold fix.
- Treating aggregate gain alone as proof of a good hold.

## What Still Looks Plausible
- A narrower stabilization rule that reduces audible jumps without dragging the anti-tone away from the candidate.
- Replay-based scoring on saved LG hold artifacts before another hardware run.
- Promoting the replay-winning normalized complex-step or fallback-relock behavior into the live tracker.
- Validating the replay winner on hardware after offline confirmation.

## Current Constraint
- The main blocker is still finding a stabilization rule that improves smoothness without destroying hold margin.

## Algorithm Overview
- Run the canonical LG baseline, then compare a candidate hold profile against it with a continuous 10-second final hold.
- Use the existing replay path as the narrow simulation surrogate for testing transition rules on saved artifacts.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `final-hold`: the 10-second verification window at the end of the LG benchmark.
- `replay`: offline re-scoring of saved benchmark artifacts before another live run.

## Most Useful Next Experiments
- Validate the replay-winning gate on the latest LG raw artifact again.
- Keep the same candidate family and compare against the canonical benchmark.
- Use a live benchmark only after replay still separates the promoted rule from the current rule.

## What To Change
- The final-hold transition rule only.
- Keep the LG source fixed at `default`.
- Keep the benchmark report schema intact.

## What Not To Spend Time On
- Broad geometry changes before the transition rule is settled.
- More benchmark plumbing changes.
- Treating the smoother as a final answer.

## Evidence Links
- [2026-06-18_14-30_lg_default_hold_margin_predictive_loose_confirmation.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_14-30_lg_default_hold_margin_predictive_loose_confirmation.md)
- [2026-06-18_14-52_lg_default_candidate_smooth_hold_confirmation.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_14-52_lg_default_candidate_smooth_hold_confirmation.md)
- [2026-06-18_15-33_lg_default_predictive_replay_validation.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_15-33_lg_default_predictive_replay_validation.md)
- [scripts/replay_phone_140hz_controller.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/replay_phone_140hz_controller.py)

## Notes
- Replay is the narrow offline surrogate for the next algorithm change.
- Hardware validation should stay second, not first.
