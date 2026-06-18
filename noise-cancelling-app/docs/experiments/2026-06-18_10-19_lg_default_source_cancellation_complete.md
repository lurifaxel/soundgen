# Current Understanding: LG default-source cancellation baseline complete

## Snapshot
- Status: `completed`
- Last updated: `2026-06-18 10:19 UTC`
- Scope: the LG H870 `default` source baseline and the canonical interleaved cancellation path around it

## What We Know
- LG PCM capture is repeatable on the LG H870.
- `default` is the strongest repeatable LG source in the current prep flow.
- The canonical LG wrapper now reports confirmation and final-hold variance.
- The interleaved 10-second hold with gentler relock produced three consecutive positive long-hold reduction runs.
- The final hold now reports source-only, cancellation, and control behavior in a repeatable one-command path.

## What Seems Non-Viable
- Treating `voice_communication` or `voice_performance` as the main LG baseline.
- Treating capture reliability as the remaining blocker.
- Using the batch sweep as the canonical comparator.
- Returning to predictive hold for this geometry as the default path.

## What Still Looks Plausible
- Using the same canonical wrapper as a stable baseline for future algorithm work.
- Tightening the hold further only if a later experiment needs more margin.
- Reusing the LG `default` path as the current repeatable cancellation benchmark.

## Current Constraint
- The measured reduction is positive and repeatable, but the variance is still visible in the report.

## Algorithm Overview
- Prep the LG testbed, enable the mic meter on `default`, run the interleaved quiet-spot search, and summarize baseline versus cancellation versus control behavior over the long hold.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `ambient`: no source output.
- `source-only`: the non-cancelled baseline.
- `anti-only`: the cancellation condition.
- `anti_vs_source_db`: measured reduction or amplification from cancellation relative to baseline.

## Most Useful Next Experiments
- Reuse the canonical wrapper as the baseline comparator for future algorithm changes.
- Keep the source fixed at `default` unless a later run proves otherwise.

## What To Change
- Keep the LG mic source pinned to `default`.
- Preserve the phone marker and heartbeat checks in the prep path.
- Keep the variance metrics visible in the canonical summary.

## What Not To Spend Time On
- Reopening the LG source-mode ranking question.
- More capture-path debugging unless `default` regresses again.
- Broad algorithm changes before the baseline is repeatable.
- Predictive hold for this geometry unless a later run shows it is strictly better.

## Evidence Links
- [2026-06-18_10-05_lg_default_source_cancellation_variance_understanding.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_10-05_lg_default_source_cancellation_variance_understanding.md)
- [2026-06-18_10-11_lg_default_source_cancellation_variance_understanding.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_10-11_lg_default_source_cancellation_variance_understanding.md)
- [runs/lg_default_source_cancellation_baseline/20260618-101316_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-101316_lg_default_source_cancellation_baseline/report.json)
- [runs/lg_default_source_cancellation_baseline/20260618-101518_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-101518_lg_default_source_cancellation_baseline/report.json)
- [runs/lg_default_source_cancellation_baseline/20260618-101707_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-101707_lg_default_source_cancellation_baseline/report.json)
- [scripts/run_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_lg_default_source_cancellation_baseline.py)

## Notes
- The main blocker has been cleared: the baseline now shows repeatable positive long-hold reduction.
- The remaining variance is informational, not blocking for the objective that was set.
