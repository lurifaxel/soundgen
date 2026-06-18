# Current Understanding: LG default-source cancellation variance

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 09:50 UTC`
- Scope: the LG H870 `default` source baseline and the interleaved cancellation path around it

## What We Know
- LG PCM capture is repeatable on the LG H870.
- `default` is still the strongest repeatable LG source in the current prep flow.
- Interleaved quiet-spot runs can reach positive confirmation reduction, but repeatability is unstable.
- The latest run still failed the final gate because the separate final control score was not being carried into the final report.
- The quiet-spot runner now preserves the separate final control score in the final summary path.
- The batch sweep still drifts more than the interleaved path.

## What Seems Non-Viable
- Treating `voice_communication` or `voice_performance` as the main LG baseline.
- Treating capture reliability as the remaining blocker.
- Using the batch sweep as the canonical comparator.
- Claiming a baseline from a single positive confirmation window.

## What Still Looks Plausible
- A repeatable LG `default`-source baseline with measurable anti-noise reduction.
- The interleaved quiet-spot wrapper as the canonical one-command path.
- A bounded harness that reports confirmation, hold, control, and variance clearly.
- A follow-up that focuses on hold stability after the baseline is repeatable.

## Current Constraint
- Run-to-run variance is still wider than the signal we need to trust.

## Algorithm Overview
- Prep the LG testbed, enable the mic meter on `default`, run the interleaved quiet-spot search, and summarize baseline versus cancellation versus control behavior.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `ambient`: no source output.
- `source-only`: the non-cancelled baseline.
- `anti-only`: the cancellation condition.
- `anti_vs_source_db`: measured reduction or amplification from cancellation relative to baseline.

## Most Useful Next Experiments
- Rerun the interleaved baseline wrapper and compare variance across three clean runs.
- Re-run the baseline wrapper now that the separate final control score is preserved in the report.
- Keep the source fixed at `default` unless a later run proves otherwise.

## What To Change
- Keep the LG mic source pinned to `default`.
- Preserve the phone marker and heartbeat checks in the prep path.
- Add or surface variance reporting in the canonical wrapper if it is not already exposed enough.

## What Not To Spend Time On
- Reopening the LG source-mode ranking question.
- More capture-path debugging unless `default` regresses again.
- Broad algorithm changes before the baseline is repeatable.
- More authority-only diagnostics without a retestable reduction path.

## Evidence Links
- [2026-06-18_09-18_quantified_lg_default_source_cancellation_baseline.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_09-18_quantified_lg_default_source_cancellation_baseline.md)
- [runs/lg_default_source_cancellation_baseline/20260618-094137_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-094137_lg_default_source_cancellation_baseline/report.json)
- [runs/phone_quiet_spot_search/20260618-094721_phone_quiet_spot_search/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260618-094721_phone_quiet_spot_search/report.json)
- [scripts/run_phone_quiet_spot_search.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_phone_quiet_spot_search.py)
- [tests/test_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/tests/test_lg_default_source_cancellation_baseline.py)

## Notes
- The main blocker is run-to-run variance, not capture reliability.
- The interleaved quiet-spot path is still the best progress path.
