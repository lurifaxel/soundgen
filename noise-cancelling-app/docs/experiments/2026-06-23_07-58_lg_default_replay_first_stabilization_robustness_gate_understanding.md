# Current Understanding: LG default-source replay-first stabilization robustness gate

## Snapshot
- Status: `active`
- Last updated: `2026-06-23 08:10 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz 10-second hold, and replay-first stabilization promotion

## What We Know
- The canonical LG benchmark is still usable as the comparator.
- The earlier `predictive-loose` candidate had the best aggregate gain, but it was not stable enough to trust.
- The blanket transition smoother made the live hold worse.
- Offline replay on the latest predictive 180 Hz raw capture ranked `complex-step normalization` and `fallback/relock logic` best at `13.127962500872684 dB`.
- `confidence gating` and `update clipping` also improved the replayed residual.
- Replay is the narrow offline surrogate for the next algorithm change.
- Replay now emits a perturbation matrix over raw-window, confidence, stability, and complex-gain settings.
- The strongest matrix cell so far is `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.5625`.
- The shorter `raw_window_sec=0.1` cells flip the top variant to `error-window length`, but the gain is much weaker.
- The selected matrix cell did not translate into a better live 3-round benchmark yet.
- A 3-round live benchmark with `complex_gain=0.5625`, `min_confidence_db=3.0`, and `min_stability_score=0.25` beat canonical on mean hold reduction, but candidate variance was still worse than canonical.
- A more conservative live benchmark with `complex_gain=0.5625`, `min_confidence_db=5.0`, and `min_stability_score=0.5` did not beat canonical on mean hold reduction.

## What Seems Non-Viable
- Snapping the live anti-tone to every candidate update.
- Using a blanket low-pass blend as the default final-hold fix.
- Treating aggregate gain alone as proof of a good hold.

## What Still Looks Plausible
- A replay-first stabilization gate that survives small perturbations better than the current rule.
- A narrower stabilization rule that reduces audible jumps without dragging the anti-tone away from the candidate.
- Hardware validation after replay confirms the gate is durable enough to matter.

## Current Constraint
- The main blocker is still choosing a stabilization rule that stays durable across the replay matrix without destroying hold margin.
- The replay logs still show `update_mismatch_count=2` and `stale_sample_count=7`, so stale telemetry remains part of the blocker.
- The latest 3-round LG benchmark under the replay-selected settings came in worse than canonical on every round.
- The latest 3-round LG benchmark under the tighter settings also failed the mean gate.

## Current Goal Contract
- Replay must rank candidate gates across raw-window, confidence, stability, and complex-gain perturbations.
- The promoted gate must rank first or tied first in replay.
- The baseline replay cell must stay within `1.0 dB` of `13.127962500872684 dB`.
- One 3-round LG validation must beat canonical by at least `0.5 dB`.
- Final-hold variance must be no worse than canonical.
- Abort if replay cannot separate the gate by `0.5 dB`, replay fields regress, prep fails twice, or two validation sets miss targets.

## Algorithm Overview
- Run the canonical LG baseline, then compare a candidate hold profile against it with a continuous 10-second final hold.
- Use the existing replay path as the narrow simulation surrogate for testing transition rules on saved artifacts and perturbations.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `final-hold`: the 10-second verification window at the end of the LG benchmark.
- `replay`: offline re-scoring of saved benchmark artifacts before another live run.

## Most Useful Next Experiments
- Inspect the replay perturbation matrix and pick the most durable candidate cell.
- Keep the same candidate family and compare against the canonical benchmark.
- Run hardware validation only after the replay matrix shows a durable winner.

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
- The next goal should improve the durable path, not just confirm the latest replay winner.
