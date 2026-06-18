# Current Understanding: LG default-source cancellation baseline

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 09:25 UTC`
- Scope: the LG H870 `default` source baseline and the cancellation comparison path around it

## What We Know
- LG PCM capture is now repeatable on the LG H870.
- `default` is the strongest repeatable LG source in the current prep flow.
- The sine null sweep completed on the LG H870 with the current `default` mic source.
- `140 Hz` had a negative best-candidate reduction and a negative best retest reduction.
- `180 Hz` produced a positive best-candidate reduction of about `14.27 dB`, but the best retest fell back below baseline.
- The authority diagnostic confirms the phone source and prep path, but it does not prove cancellation by itself.

## What Seems Non-Viable
- Treating `voice_communication` or `voice_performance` as the main LG baseline.
- Treating capture reliability as the remaining blocker.
- Using a manual, multi-step run as the long-term path for this goal.
- Treating the current cancellation seed as repeatable without retuning.

## What Still Looks Plausible
- A repeatable LG `default`-source baseline with measurable anti-noise reduction.
- A tighter `180 Hz` seed or nearby retune that preserves the positive reduction.
- Three clean runs that stay above the silence floor and produce comparable summary numbers.
- A bounded harness that future agents can rerun without reconstructing setup state by hand.

## Current Constraint
- We still need repeatable positive reduction on hardware. The current seed can improve, but it does not hold across retest.

## Algorithm Overview
- Prep the LG testbed, enable the mic meter on `default`, run the phone-aware source authority comparison, and summarize ambient versus source-only versus anti-only levels.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `ambient`: no source output.
- `source-only`: the non-cancelled baseline.
- `anti-only`: the cancellation condition.
- `anti_vs_source_db`: the measured reduction, or amplification, from cancellation relative to baseline.

## Most Useful Next Experiments
- Rerun the sweep around the positive `180 Hz` candidate and confirm whether the reduction survives retest.
- Repeat the best candidate three times and compare the spread.
- If the reduction is unstable, tune anti amplitude before changing the source choice.

## What To Change
- Keep the LG mic source pinned to `default`.
- Use the sweep harness instead of assembling prep and comparison steps manually.
- Preserve the phone marker and heartbeat checks in the prep path.

## What Not To Spend Time On
- Reopening the LG source-mode ranking question.
- More capture-path debugging unless `default` regresses again.
- Broad algorithm changes before the baseline is repeatable.
- More authority-only diagnostics without a retestable reduction path.

## Evidence Links
- [2026-06-18_08-01_lg_pcm_capture_reliability_understanding.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_08-01_lg_pcm_capture_reliability_understanding.md)
- [2026-06-18_09-18_quantified_lg_default_source_cancellation_baseline.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_09-18_quantified_lg_default_source_cancellation_baseline.md)
- [runs/phone_sine_null_sweep/20260618-092908_phone_sine_null_sweep/report.json](/Users/axel/Dev/soundgen/noise-cancelling-app/runs/phone_sine_null_sweep/20260618-092908_phone_sine_null_sweep/report.json)
- [scripts/run_phone_sine_null_sweep.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_phone_sine_null_sweep.py)
- [scripts/run_phone_source_authority.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_phone_source_authority.py)

## Notes
- The main blocker is repeatability of the cancellation seed.
- The authority check is useful for prep and loudness context, but the sweep is the real progress path.
