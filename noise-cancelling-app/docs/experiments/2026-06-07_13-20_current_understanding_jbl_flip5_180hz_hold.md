# Current Understanding: JBL Flip 5 180 Hz hold

## Snapshot
- Status: `active`
- Last updated: 2026-06-07 13:20 UTC
- Scope: 180 Hz tracker and hold behavior on the current JBL Flip 5 / MacBook / phone setup

## What We Know
- `sounddevice` can see `JBL Flip 5` again.
- Deterministic prep still works and leaves the phone app foregrounded with mic meter active.
- The short health diagnostic can still fail the source visibility gate at `0.06` and `0.10` source amplitude.
- The direct 5 s predictive hold still failed on the current geometry.
- The latest direct hold finished at `reduction_db = -16.98858692476906` and `final_reduction_db = -9.68837452439147`.

## What Seems Non-Viable
- Repeating the same low-amplitude health diagnostic and expecting it to clear reliably.
- Treating PortAudio visibility alone as proof that the live hold is ready.
- Assuming the current relock tweaks are enough without another live confirmation.

## What Still Looks Plausible
- Software-only tracker iteration on saved artifacts.
- Raising or reshaping the source-visibility diagnostic if we want live validation to proceed.
- Another bounded live hold after the visibility gate is tuned or a tracker change materially improves replay.

## Current Constraint
- The source-visibility gate is still too fragile for the current live 180 Hz path, and the hold itself remains unstable.

## Algorithm Overview
- The pipeline uses deterministic phone/Mac prep, a short health diagnostic, and then a 180 Hz predictive hold with cached setup and authority pointers.
- The tracker now relocks to the current candidate phase and decays amplitude on worsening tone, but the live path is still not stable.

## Domain Terms
- `PortAudio`: the Mac audio layer used by `sounddevice` to open the JBL output.
- `health diagnostic`: the short source and anti visibility check before the main hold.
- `relock`: snapping the tracker back toward the best seen candidate when tone worsens.
- `source visibility gate`: the minimum signal strength required before the live run is allowed to proceed.
- `reduction_db`: the raw-tone reduction versus control.

## Most Useful Next Experiments
- Replay the tracker on saved artifacts and keep tuning update rules.
- Try a slightly stronger or better-shaped source-visibility diagnostic if live validation is needed.
- Run one short live hold only after a material software change or a clear visibility improvement.

## What To Change
- Keep the cached pointer path and fast prep.
- Consider a less conservative source-visibility check for this geometry.
- Continue small tracker changes, one at a time, on saved artifacts first.

## What Not To Spend Time On
- Repeating the same low-amplitude health check without changing the threshold or geometry.
- More live holds before the source gate is reliable enough to clear consistently.

## Evidence Links
- [2026-06-07_13-19_jbl_flip5_tracker_relock_validation.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-07_13-19_jbl_flip5_tracker_relock_validation.md)
- [2026-06-07_13-11_180hz_live_relock_validation.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-07_13-11_180hz_live_relock_validation.md)
- [2026-06-07_13-15_180hz_tracker_relock_decay.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-07_13-15_180hz_tracker_relock_decay.md)

## Notes
- The JBL Flip 5 is visible again, but the live chain is still not stable enough to call the hold solved.
