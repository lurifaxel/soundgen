# Current Understanding: LG 180 Hz source-only gate

## Snapshot
- Status: `active`
- Last updated: `2026-06-25 06:55 UTC`
- Scope: LG `180 Hz` search constraints plus the current phone/JBL authority blocker

## What We Know
- The source-only gate now rejects the recent `128`, `96`, and `112` tap promotions.
- The backtest also rejected the fourth recent promotion root.
- The gate keeps canonical as a guardrail, but source-only reduction is the primary filter.
- The stable `48-tap` baseline is still the comparison floor.
- The older positive `180 Hz` basin around `0.000927502 @ 201.983 deg` did not reproduce.
- The exact controller retest failed at `-7.160312851215579 dB`.
- The skip-calibration retest failed at `-7.746492644232617 dB`.
- The skip-calibration run also froze on stale telemetry near the end of the hold.
- The later `183.1605 deg` family confirmed at `-3.3001879448567806 dB`.
- That family then failed its final hold at `-0.46366538132983237 dB` tone reduction.
- The `349.6826 deg` family looked strong in short windows but failed confirmation and hold.
- That family failed its final hold at `-38.635079235781255 dB` tone reduction.
- The `243.548 deg` family did not recover the near-zero hold miss.
- That family failed its final hold at `-15.169654629360679 dB` tone reduction.
- The `63.511 deg` family failed flat at `0.0 dB`.
- The `214.658 deg` family also failed flat at `0.0 dB`.
- Deterministic phone testbed prep still works.
- The hardware moved shortly before the latest run, so the newest flat result may reflect a geometry change.
- A fresh post-move LG default baseline still showed `0.0 dB` final-hold reduction.
- The moved setup did not recover a usable source-only comparator.
- The strongest replay-selected family on the moved setup still missed source-only.
- That family had positive canonical delta, but the source-only mean was `-13.075213239607645 dB`.
- The new `315 deg` family is the first moved-geometry basin with a positive source-only final hold.
- That family reached `9.300878625675843 dB` final-hold reduction and was selected by the calibrated gate screen.
- The fresh bounded smoke on the moved setup did not hold up.
- It ended at `0.01725497645501406 dB` final-hold reduction.
- The confirmation mean was `-27.23906180965193 dB`.
- The `124.4036 deg` replay family is the first moved-geometry branch that stayed positive in the predictive hold.
- That family ended at `7.476354411712116 dB` final-hold reduction.
- The confirmation for that family was flat at `0.0 dB`.
- The derived gate summary for that family was selected by the calibrated gate screen.
- A dedicated smoke on that branch failed the success gate.
- The corrected target-tone telemetry invalidated the earlier `140 Hz @ 0.08` optimism.
- The corrected `140 Hz @ 0.08` rerun collapsed to `0.0 dB` source-tone delta.
- The corrected `140 Hz @ 0.12` rerun also collapsed flat on the same geometry.
- The hardware moved again before the latest rebaseline.
- The fresh post-move `140 Hz @ 0.12` rerun measured `-10.725202494735882 dB` source-tone delta.
- The current setup still has no phone-visible `140 Hz` source condition.
- The broader post-move sweep over `120`, `140`, `160`, and `180 Hz` at `0.12` and `0.18` found no passing candidate.
- Every completed candidate stayed at `0.0 dB` source-over-ambient tone delta.
- The `160 Hz @ 0.18` branch lit the anti path only and failed on source authority plus repeat stability.

## What Seems Non-Viable
- Reusing the same `201.983 deg` basin.
- Reusing the later `183 deg` family as a direct promotion path.
- Reusing the `349.6826 deg` family as a direct promotion path.
- Reusing the `243.548 deg` family as a direct promotion path.
- Reusing the `63.511 deg` family as a direct promotion path.
- Reusing the `214.658 deg` family as a direct promotion path.
- Treating calibration changes alone as enough to recover the positive hold.
- Treating canonical improvement as sufficient when source-only reduction stays negative.

## What Still Looks Plausible
- A materially different `180 Hz` candidate family outside the tested near-miss basins.
- Another distinct near-zero family from the June 6 history.
- A search that finds a new source-only-positive candidate before hardware.
- A single bounded hardware smoke after the gate admits a genuinely new family.
- A fresh physical placement that restores a phone-visible source authority condition.
- The `124.4036 deg` family is now the best concrete next branch.
- The `124.4036 deg` family is not durable enough to promote.

## Current Constraint
- Candidate quality is still the blocker.
- The gate and prep path are usable.
- The current search basin is not.
- The current physical placement does not yet support the pre-search authority gate.
- The moved hardware setup likely changed the comparator enough that the old basin is no longer reliable.
- The `124.4036 deg` family needs canonical screening before any separate promotion smoke.
- The `124.4036 deg` family did not survive a dedicated smoke, so it should not be the next promotion path.
- The current geometry now has an explicit failure report, not just missing positives.

## Algorithm Overview
- Backtest promotion artifacts against source-only and canonical metrics.
- Reject candidates that are negative on source-only hold reduction.
- Screen only a materially different `180 Hz` family before any hardware smoke.

## Domain Terms
- `source-only reduction`: final-hold reduction versus the source-only control window.
- `canonical`: the stable comparison baseline used as a guardrail.
- `final hold`: the long hold window used to judge durability.
- `stale telemetry`: telemetry that is old enough to freeze predictive updates.

## Most Useful Next Experiments
- Restore one phone-visible source authority condition on the current geometry.
- Only resume offline `180 Hz` family promotion after that physical gate passes.
- Run the gate on the resulting candidate summaries.
- Promote only one gate-passing candidate to one bounded hardware smoke.
- Do not keep spending hardware runs on the `315 deg` basin.
- Build and screen a gate-readable summary for the `124.4036 deg` family only after rebaselining.

## What To Change
- Keep ranking tied to source-only reduction first.
- Keep canonical as a guardrail only.
- Treat absolute source visibility as a hard prerequisite.
- Avoid repeating the same seed basin unless new offline evidence appears.

## What Not To Spend Time On
- More retests of the exact `201.983 deg` basin.
- More calibration-only tweaks to the same seed.
- More hardware smokes without a visible source condition.

## Evidence Links
- [Source-only gate shift](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-24_13-42_lg_180hz_source_only_gate_shift.md>)
- [Promotion backtest](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-24_13-11_lg_180hz_hardware_calibrated_final_hold_gate_backtest.md>)
- [Exact controller retest](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-24_13-54_lg_180hz_successful_hold_controller_retest.md>)
- [Skip-calibration retest](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-24_13-55_lg_180hz_successful_hold_controller_skip_calibration.md>)
- [183-degree family search](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-24_14-05_lg_180hz_183deg_family_search.md>)
- [349-degree family search](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-24_14-05_lg_180hz_349deg_family_search.md>)
- [Post-move authority rebaseline](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-25_06-54_lg_140hz_post_move_authority_rebaseline.md>)
- [Post-move authority broad sweep](</Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-25_06-59_lg_post_move_authority_broad_sweep.md>)

## Notes
- The next milestone is restoring source authority on the current geometry.
- Resume offline family screening only after accepting the new physical baseline.
- The replay-selected family is still not a viable promotion path on the moved geometry.
- The `315 deg` family did not survive a fresh bounded smoke on the moved setup.
- The `124.4036 deg` family is the strongest moved-geometry branch so far, but it still needs canonical screening.
- The `124.4036 deg` family is the strongest moved-geometry branch so far, but it was not stable enough to keep.
- The new authority-gate loop is in place and now writes a machine-readable recommendation report.
- The corrected authority reruns show no viable `140 Hz` source on the current setup.
- The broader sweep also failed, so the next milestone is physical re-placement, not algorithm tuning.
