# Current Understanding: LG default-source cancellation variance

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 10:05 UTC`
- Scope: the LG H870 `default` source baseline and the interleaved cancellation path around it

## What We Know
- LG PCM capture is repeatable on the LG H870.
- `default` is still the strongest repeatable LG source in the current prep flow.
- The quiet-spot runner now preserves the separate final control score when that path is used.
- The 10-second hold is now being exercised directly instead of being truncated.
- The interleaved hold path survives the duration gate, but reduction still varies run to run.
- Recent interleaved runs produced positive confirmation means around `1.74 dB` and `0.87 dB`, but final hold reduction still flipped around zero.
- The canonical LG wrapper now reports confirmation and final-hold variance, not just means.
- Built-in predictive hold did not improve the long-hold reduction on this geometry.

## What Seems Non-Viable
- Treating `voice_communication` or `voice_performance` as the main LG baseline.
- Treating capture reliability as the remaining blocker.
- Using the batch sweep as the canonical comparator.
- Claiming a stable baseline from confirmation alone.

## What Still Looks Plausible
- A repeatable LG `default`-source baseline with measurable anti-noise reduction.
- The interleaved quiet-spot wrapper as the canonical one-command path.
- A bounded harness that reports confirmation, hold, control, and variance clearly.
- A follow-up that tightens hold adaptation or predictive tracking after the baseline is repeatable.

## Current Constraint
- Run-to-run variance and hold adaptation are still wider than the signal we need to trust.

## Algorithm Overview
- Prep the LG testbed, enable the mic meter on `default`, run the interleaved quiet-spot search, and summarize baseline versus cancellation versus control behavior over the long hold.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `ambient`: no source output.
- `source-only`: the non-cancelled baseline.
- `anti-only`: the cancellation condition.
- `anti_vs_source_db`: measured reduction or amplification from cancellation relative to baseline.

## Most Useful Next Experiments
- Rerun the interleaved baseline wrapper and compare the 10-second hold across three clean runs.
- Try tighter hold adaptation or predictive tracking if the long hold still drifts around zero.
- Use the new variance fields to decide whether to widen or narrow the hold search window.
- Do not promote predictive hold in the canonical path unless a repeat run beats the plain interleaved hold.
- Keep the source fixed at `default` unless a later run proves otherwise.

## What To Change
- Keep the LG mic source pinned to `default`.
- Preserve the phone marker and heartbeat checks in the prep path.
- Keep the long hold exercised at the real target duration.
- Keep the variance metrics visible in the canonical summary.

## What Not To Spend Time On
- Reopening the LG source-mode ranking question.
- More capture-path debugging unless `default` regresses again.
- Broad algorithm changes before the baseline is repeatable.
- More authority-only diagnostics without a retestable reduction path.

## Evidence Links
- [2026-06-18_09-50_lg_default_source_cancellation_variance_understanding.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_09-50_lg_default_source_cancellation_variance_understanding.md)
- [runs/lg_default_source_cancellation_baseline/20260618-095737_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-095737_lg_default_source_cancellation_baseline/report.json)
- [runs/lg_default_source_cancellation_baseline/20260618-100034_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-100034_lg_default_source_cancellation_baseline/report.json)
- [runs/lg_default_source_cancellation_baseline/20260618-100321_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-100321_lg_default_source_cancellation_baseline/report.json)
- [scripts/run_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_lg_default_source_cancellation_baseline.py)
- [scripts/run_phone_quiet_spot_search.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_phone_quiet_spot_search.py)
- [tests/test_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/tests/test_lg_default_source_cancellation_baseline.py)

## Notes
- The main blocker is now hold stability and variance, not control capture plumbing.
- The interleaved quiet-spot path is still the best progress path.
