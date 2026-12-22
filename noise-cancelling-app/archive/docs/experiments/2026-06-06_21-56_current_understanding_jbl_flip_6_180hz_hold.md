# Current Understanding: JBL Flip 6 180 Hz hold path

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-06 21:56 UTC`
- Scope: the current `JBL Flip 6` / MacBook / phone 180 Hz hold flow, including harness changes and today’s live validation attempts

## What We Know
- The moved geometry is real, and the hardware chain still works.
- The quick hardware diagnostic passed with `JBL Flip 6` as the source.
- The 180 Hz launcher now defaults to `JBL Flip 6` and uses `JBL Flip 6` in tests.
- The common retry path now uses cached pointer files for setup, authority, seed, and wrapper reports.
- The 180 Hz diagnostic path is shorter and quieter than it was earlier today.
- The best live hold path can produce a positive reduction, but the room demo path is not yet stable across runs.

## What Seems Non-Viable
- Repeating the old `JBL Flip 5` assumptions is no longer useful.
- Scanning run trees on every retry is unnecessary when pointer files are present.
- Treating telemetry confidence as more important than raw-audio scoring is not a good default.
- Blindly rerunning the same live hold after a failure does not add much without a state change.

## What Still Looks Plausible
- The current `JBL Flip 6` geometry still supports a valid 180 Hz hold candidate.
- The software-only path can still improve the retry loop.
- A fresh live validation is still worth trying after a meaningful software change or state change.

## Current Constraint
- The remaining blocker is external-state instability for repeated live runs, not the raw capture harness.
- The PortAudio-visible device path was the limiting factor in the later failed hold attempts.

## Algorithm Overview
- The predictive 180 Hz path seeds from the latest authority report, then runs the quiet-spot search with raw-audio scoring and a bounded final hold.
- The wrapper now reuses cached report pointers first and falls back only when a pointer is missing or stale.
- The final hold target is still `5 s` at `5 dB`, with rare hardware validation after material software improvement.

## Domain Terms
- `JBL Flip 6`: the current source speaker.
- `MacBook Pro Speakers`: the anti-noise output.
- `raw-audio scoring`: comparing the captured phone WAVs directly.
- `cached pointer file`: a small JSON file that points to the latest useful report or seed.
- `authority report`: a health or calibration run that shows whether the source and anti paths are visible.
- `seed candidate`: the initial anti-tone guess used to start the 180 Hz search.

## Most Useful Next Experiments
- Run one live 5 second hold only after a meaningful software-side improvement or a real device/state change.
- If a live run fails, inspect the exact report path and pointer chain before retrying.
- Keep using the cached-pointer retry path instead of re-scanning directories.

## What To Change
- Keep the `JBL Flip 6` default in every 180 Hz launcher.
- Keep the shorter diagnostic defaults and zero default retries.
- Only tighten the hardware path further if it does not weaken fallback safety.

## What Not To Spend Time On
- Rebuilding the old `JBL Flip 5` flow.
- Adding more retries without a new hypothesis.
- Removing fallback scans that protect against missing or stale pointers.

## Evidence Links
- [JBL Flip 6 hardware diagnostic](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-06_07-52_jbl-flip-6_hardware_diagnostic.md)
- [Thresholded 180 Hz goal snapshot](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-06_07-58_current_goal_180hz_thresholded_validation.md)
- [Failed audible hold demo](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-06_14-43_jbl_flip6_audible_hold_demo.md)
- [Failed fixed-candidate playback](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-06_15-27_jbl_flip6_fixed_candidate_playback.md)

## Notes
- The software harness is much cheaper now than it was at the start of today.
- The live hold path is still fragile enough that a failed run does not justify repeated identical retries.
