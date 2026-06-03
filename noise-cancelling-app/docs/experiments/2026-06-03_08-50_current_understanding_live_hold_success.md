# Current Understanding: live hold success

## Snapshot
- Status: `active`
- Last updated: `2026-06-03 08:50 UTC`
- Scope: the current live JBL / Mac / Android quiet-spot path, including the 2-second and 6-second hold evidence

## What We Know
- The calibration-seeded `140 Hz` quiet-spot SPSA path is the currently most promising live algorithm on this setup.
- The live 2-second hold passed on the current JBL / Mac / Android setup with interleaved source-only control:
  - best confirmed candidate: `140 Hz / 0.1046875 / 281.38125°`
  - final 2-second hold tone reduction: `7.47 dB`
  - success gate: `6 dB for 2 s`
- The live 6-second hold also passed on the same setup:
  - best confirmed candidate: `140 Hz / 0.0784375 / 287.00625°`
  - final 6-second hold tone reduction: `15.46 dB`
  - success gate: `6 dB for 6 s`
- The longer hold used interleaved source-only control and 1-second frozen-phase segments, which made the live reduction measurable against a nearby control window.
- The current geometry no longer looks like a hard blocker for short or mid-length holds. The live hold problem is now solvable on the current hardware and placement.

## What Seems Non-Viable
- Treating the old long-hold failures as evidence that the current setup is impossible. The latest live evidence contradicts that.
- Expecting realtime `nlms`, `rls`, or `ap` to become the main live quiet-spot solution. The earlier algorithm comparison still did not support that path on this hardware.
- Replaying stale quiet-spot candidates after geometry changes. The good candidate is geometry-specific and should be re-evaluated when the setup moves.

## What Still Looks Plausible
- Further hold-stability improvement if the goal changes from `6 s` to longer durations.
- A geometry or placement improvement if the next target is a more comfortable or more robust demo.
- A broader comparison sweep if the next question is about algorithm ranking rather than hold length.

## Current Constraint
- The live hold now works for `6 s`, but the exact long-term ceiling and stability margin are still not fully known.
- The current signal quality depends on keeping the human-audible routing explicit and the phone heartbeat healthy.

## Algorithm Overview
- The live proof path is a calibration-seeded `140 Hz` quiet-spot SPSA search followed by a final hold stage.
- The hold stage uses interleaved source-only control and frozen-phase 1-second segments for the 6-second proof.
- The phone heartbeat supplies low-frequency telemetry and the Mac generates the anti-tone on `MacBook Pro Speakers`.

## Domain Terms
- `dBFS`: digital signal level relative to full scale; lower is quieter in the measured pipeline.
- `quiet spot`: the phone-mic position where anti-noise should cancel the source most strongly.
- `SPSA`: a small-step search that perturbs amplitude and phase and keeps the direction that improves the score.
- `interleaved control`: alternating the candidate hold with a matching source-only window so the improvement is measured against nearby baseline conditions.
- `frozen phase`: keeping the anti-tone phase fixed during the final hold instead of continuously re-locking it.
- `6 dB`: a clearly audible and measurable reduction, used here as the proof threshold.

## Most Useful Next Experiments
1. If more proof is needed, measure whether the same 6-second hold still works after a small placement change.
2. If the next target is longer stability, try extending the hold beyond 6 seconds with the same pattern.
3. If the next question is algorithm ranking, use the current hold success as the baseline and compare other branches against it.

## What To Change
- Keep the Mac output explicitly routed to `MacBook Pro Speakers` for sanity checks.
- Keep the phone heartbeat preflight in the loop before each live hold.
- Keep interleaved source-only control for any future live hold proof.

## What Not To Spend Time On
- Realtime `nlms`, `rls`, or `ap` as the primary quiet-spot solution on this hardware.
- Replaying old quiet-spot winners without checking geometry.
- Long-hold tuning without a control comparison window.

## Evidence Links
- [Live 2 s hold experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_08-35_live_2s_hold_spsa.md)
- [Live 6 s hold experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_08-49_live_6s_hold_spsa.md)
- [Goal snapshot](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_08-47_current_goal.md)

## Notes
- The 6-second result is the stronger proof. The 2-second result remains useful because it showed the short-hold path was viable before the longer hold was attempted.
