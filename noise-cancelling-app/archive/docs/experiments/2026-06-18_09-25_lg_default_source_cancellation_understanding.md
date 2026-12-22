# Current Understanding: LG default-source cancellation baseline

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 09:25 UTC`
- Scope: the LG H870 `default` source baseline and the cancellation comparison path around it

## What We Know
- LG PCM capture is now repeatable on the LG H870.
- `default` is the strongest repeatable LG source in the current prep flow.
- The batch sine null sweep showed drift between baseline and candidate blocks.
- The interleaved quiet-spot search on `180 Hz` produced confirmation means of about `3.24 dB` and `0.84 dB` on two separate runs.
- The same interleaved runs still did not satisfy the long hold gate, so the hold path is still weaker than the confirmation path.
- The authority diagnostic confirms the phone source and prep path, but it does not prove cancellation by itself.

## What Seems Non-Viable
- Treating `voice_communication` or `voice_performance` as the main LG baseline.
- Treating capture reliability as the remaining blocker.
- Using a manual, multi-step run as the long-term path for this goal.
- Treating the batch sweep as a stable baseline comparator.

## What Still Looks Plausible
- A repeatable LG `default`-source baseline with measurable anti-noise reduction.
- The interleaved `180 Hz` baseline wrapper as the canonical one-command path.
- Three clean runs that stay above the silence floor and produce comparable summary numbers.
- A bounded harness that future agents can rerun without reconstructing setup state by hand.

## Current Constraint
- The reduction is repeatable in the confirmation window, but the run-to-run spread is still wider than ideal.

## Algorithm Overview
- Prep the LG testbed, enable the mic meter on `default`, run the interleaved quiet-spot search at `180 Hz`, and summarize baseline versus cancellation versus confirmation repeats.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `ambient`: no source output.
- `source-only`: the non-cancelled baseline.
- `anti-only`: the cancellation condition.
- `anti_vs_source_db`: the measured reduction, or amplification, from cancellation relative to baseline.

## Most Useful Next Experiments
- Rerun the interleaved baseline wrapper and confirm the repeatability mean stays positive.
- If the hold gate still fails, treat hold stability as a separate follow-up.
- Keep the source fixed at `default` unless a later run proves otherwise.

## What To Change
- Keep the LG mic source pinned to `default`.
- Use the interleaved baseline wrapper instead of assembling prep and comparison steps manually.
- Preserve the phone marker and heartbeat checks in the prep path.

## What Not To Spend Time On
- Reopening the LG source-mode ranking question.
- More capture-path debugging unless `default` regresses again.
- Broad algorithm changes before the baseline is repeatable.
- More authority-only diagnostics without a retestable reduction path.

## Evidence Links
- [2026-06-18_08-01_lg_pcm_capture_reliability_understanding.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_08-01_lg_pcm_capture_reliability_understanding.md)
- [2026-06-18_09-18_quantified_lg_default_source_cancellation_baseline.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_09-18_quantified_lg_default_source_cancellation_baseline.md)
- [runs/phone_quiet_spot_search/20260618-093610_phone_quiet_spot_search/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_quiet_spot_search/20260618-093610_phone_quiet_spot_search/report.json)
- [runs/lg_default_source_cancellation_baseline/20260618-093928_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-093928_lg_default_source_cancellation_baseline/report.json)
- [runs/lg_default_source_cancellation_baseline/20260618-094137_lg_default_source_cancellation_baseline/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/lg_default_source_cancellation_baseline/20260618-094137_lg_default_source_cancellation_baseline/report.json)
- [scripts/run_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_lg_default_source_cancellation_baseline.py)
- [scripts/run_phone_quiet_spot_search.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_phone_quiet_spot_search.py)

## Notes
- The main blocker is run-to-run variance, not capture reliability.
- The interleaved quiet-spot path is the real progress path.
