# Current Understanding: LG default-source candidate smooth hold

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 14:57 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz 10-second hold, and the candidate transition smoothing attempt

## What We Know
- The canonical LG benchmark is still usable as a comparator.
- The candidate transition smoother was easy to implement, but it made the hold worse on the next 3-round benchmark.
- The smoother run produced `0 / 3` positive candidate rounds and a mean candidate-minus-canonical final-hold delta of `-1.6263051969678604 dB`.
- The earlier `predictive-loose` candidate still showed the best aggregate gain before smoothing, but it was not stable enough to trust.

## What Seems Non-Viable
- Snapping the live anti-tone to every candidate update.
- Using a blunt low-pass blend as the default final-hold fix.
- Treating aggregate gain alone as proof of a good hold.

## What Still Looks Plausible
- A more selective transition rule that reduces audible jumps without dragging the anti-tone away from the candidate.
- A narrower stabilization change that keeps the better `predictive-loose` geometry but softens only the worst updates.
- A benchmark that keeps the same schema while testing a smaller update rule.

## Current Constraint
- The main blocker is not just cadence stability anymore; it is finding a stabilization rule that improves smoothness without destroying hold margin.

## Algorithm Overview
- Run the canonical LG baseline, then compare a candidate hold profile against it with a continuous 10-second final hold and a separate control window.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `final-hold`: the 10-second verification window at the end of the LG benchmark.
- `transition smoothing`: blending a new live candidate toward the current one before applying it to the anti-tone state.

## Most Useful Next Experiments
- Try a smaller or conditional transition blend instead of a global low-pass.
- Keep the same benchmark and the same candidate family.
- Check whether the candidate can keep a positive mean while reducing the audible jumps.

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
- [scripts/run_phone_quiet_spot_search.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_phone_quiet_spot_search.py)

## Notes
- The next stabilization attempt should be narrower than a blanket blend.
