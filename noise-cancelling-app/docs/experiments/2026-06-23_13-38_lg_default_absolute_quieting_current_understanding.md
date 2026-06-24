# Current Understanding: LG default iterative simulation-hardware loop

## Snapshot
- Status: `running`
- Last updated: `2026-06-23 19:39 UTC`
- Scope: LG H870 `default` source, simulation-first candidate search, replay-backed seed selection, and bounded hardware validation

## What We Know
- Deterministic phone/Mac prep succeeds.
- The JBL source is visible again and the phone heartbeat is healthy.
- The latest offline replay pass selected `raw_window_sec=0.2`, `min_confidence_db=0.25`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1`.
- That replay cell replayed `6 / 6` updates with `0` mismatches and ranked best by durability.
- A second replay pass on trial-05 selected the same cell and ranked it lower.
- The latest live-artifact replay searches on round-03, round-04, and round-05 all failed the absolute hardware target.
- The round-04 replay search selected a better raw-capture cell than the earlier replay frontier, but the hardware benchmark still failed.
- The round-05 replay search was worse and did not produce a usable hardware candidate.
- The earlier-round replay sweep on round-01 and round-02 did not beat the current replay frontier.
- Round-01 selected `raw_capture_rms_reduction_db = -16.304564612617668`.
- Round-02 selected `raw_capture_rms_reduction_db = -9.923488563834212`.
- The live replay families have not closed the absolute target gap.
- The quick offline probe now includes phone-validation and no-signal slices before shortlist ranking.
- The quick mode now spread-samples the grid and fully validates the shortlist.
- The quick mode now defers full baseline evaluation until after shortlist selection.
- The quick mode now reuses identical simulation results across repeated evaluations.
- The quick mode no longer computes an unused train summary during quick screening.
- The quick mode now limits only the scenario slices it actually uses.
- The quick mode now promotes passing screened candidates before any fallback candidate.
- The quick mode now promotes only one fallback candidate when no screened candidate passes.
- The full-candidate ranking now prefers no-cancellation source-only delta before generic robustness.
- The full offline search surfaced a better narrowband winner with `filter_len=112`, `step_size=0.0225`, `leak=1e-06`, and `output_limit=0.7`.
- That candidate passed the offline gate, but the one-round hardware smoke still failed versus canonical.
- The 128-tap promotion failed the one-round hardware smoke and the live profile reverted to the 48-tap narrowband profile.
- The 96-tap lower-output branch also failed the one-round hardware smoke.
- The 112-tap lower-output branch also failed the one-round hardware smoke.
- The current blocker is now that every promoted one-round smoke has failed versus source-only.
- The live profile is back on the stable 48-tap narrowband baseline.
- The full simulation pass found a better offline winner with `filter_len=80`, `step_size=0.0225`, `leak=1e-5`, and `output_limit=0.7`.
- The refined full simulation pass found an even better winner with `filter_len=64`, `step_size=0.0225`, `leak=1e-5`, and `output_limit=0.9`.
- The live controller profile now uses that refined narrowband winner.
- Best refined validation robust score was `13.819540285492096`.
- Best refined phone-validation robust score was `13.301902835242599`.
- The updated narrowband profile did not pass the five-round hardware acceptance benchmark.
- Five-round mean final-hold reduction was `-9.185999013506654 dB`.
- `2 / 5` rounds were positive on final-hold reduction.
- The latest offline quick retry surfaced `filter_len=64`, `step_size=0.03`, `leak=1e-5`, `output_limit=0.7`, but it was weaker than the currently promoted profile on validation quality.
- The latest broad offline pass surfaced `filter_len=96`, `step_size=0.03`, `leak=1e-5`, `output_limit=0.7`, but it still did not beat the current promoted profile on validation quality.
- The broader offline winner failed the one-round hardware smoke and was worse than canonical on final-hold reduction.
- The ranking change now prefers worst-case reduction first, and the latest `80`-tap offline winner still failed the one-round hardware smoke.
- The JBL Flip 5 is connected again, so the hardware blocker is back to candidate quality rather than device visibility.
- The refined narrowband profile improved the live mean final-hold reduction to `-8.594889159639916 dB`.
- The refined five-round run still failed the acceptance gate.
- `1 / 5` rounds were positive on final-hold reduction.
- The current blocker is still finding a candidate that satisfies the absolute target, not just the relative benchmark gate.
- The follow-up offline refinement was interrupted before completion.
- The retry of the follow-up offline refinement was interrupted before completion.
- The work is still blocked by candidate quality on the absolute metric.

## What Seems Non-Viable
- Treating canonical-relative improvement as enough proof of absolute quieting.
- Promoting the current replay-selected family as a final answer.
- Repeating the same family without new offline evidence.
- Switching to trial-05 as a stronger family.
- Assuming earlier live rounds are automatically better replay seeds.
- Relying on the quick screen as the main offline decision point.
- Running hardware without the JBL source output device being visible.
- Treating the current narrowband winner as final hardware evidence.
- Treating the refined narrowband winner as sufficient hardware proof.

## What Still Looks Plausible
- A different offline seed that improves absolute source-only quieting and still stays durable.
- A replay pass that optimizes for absolute baseline reduction, not only candidate-vs-canonical delta.
- Another bounded hardware validation if a new offline winner appears.
- A broader simulation search that ranks against phone-like and safety slices before hardware.
- The replay frontier may need a different ranking signal or a broader source artifact search.
- The loop can continue only if the search objective is broadened or the hardware criterion is relaxed.
- The refined live result is slightly better than the previous one, but still insufficient.

## Current Constraint
- Candidate quality still matters, because the live benchmark has not hit the absolute target.
- Live hardware validation is blocked by candidate quality, not device visibility.
- The replay frontier is still not finding a seed that closes the absolute gap.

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
- Rank full-evaluated candidates by no-cancellation source-only delta before generic robustness.
- Prefer low-saturation passing candidates in the quick shortlist.
- Stop repeating the same family unless replay can improve its absolute score.
- Treat earlier live rounds as data points, not preferred seeds by default.
- Bring the JBL Flip 5 source back before any further hardware benchmark.
- Feed the failed hardware result back into simulation and search nearby profile settings.
- Feed the refined hardware result back into simulation and search nearby profile settings.

## What To Change
- Tighten the replay ranking around absolute source-only reduction.
- Keep replay durability and stale-telemetry checks in the selector.
- Improve the offline search order or sampling so quick passes cover the useful space.
- Keep quick mode cheap by deferring baseline-suite work until shortlist selection.
- Keep quick mode cheap by caching identical scenario simulations across screening and shortlist work.
- Keep quick mode cheap by dropping screening-only work that is never consumed.
- Keep quick mode cheap by limiting only the scenario slices used by the quick probe.
- Keep quick mode cheap by promoting passing candidates before fallback candidates.
- Keep quick mode cheap by using a single fallback candidate when the quick gate finds none.
- Use the current offline winner only as a reference point.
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
- [Earlier-round replay sweep](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_21-05_lg_default_earlier_round_replay_sweep.md>)
- [Full simulation search pass](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_18-40_lg_default_full_simulation_search_pass.md>)
- [Narrowband profile hardware validation](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-23_19-05_lg_default_narrowband_profile_hardware_validation.md>)

## Notes
- The latest hardware runs are useful because they show the replay frontier is still not enough.
- The main blocker is still candidate quality, not setup.
- The current loop blocker is candidate quality on the absolute metric, not prep reliability.
- The current loop blocker is still candidate quality on the absolute metric, not prep reliability.
