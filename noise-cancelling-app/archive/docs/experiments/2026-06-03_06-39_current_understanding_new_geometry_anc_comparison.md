# Current Understanding: new-geometry ANC comparison

## Snapshot
- Status: `active`
- Last updated: `2026-06-03 06:39 UTC`
- Scope: comparison of the repo-native realtime controller, `padasip`-backed realtime controllers, the path-aware tone branch, and the calibration-seeded quiet-spot SPSA path, now including the new 5 m source geometry

## What We Know
- The harness now defaults to a human-audible Mac output path for sanity checks instead of inheriting a silent or wrong-device route. In practice, the GUI and CLI now prefer `MacBook Pro Speakers` when they are visible.
- The phone/server path is alive again on the current setup: `adb reverse` is working, the phone heartbeat is present, and the phone app is on the expected screen.
- The new 5 m source geometry still produces measurable source energy at the phone mic, so the source is not disappearing into the room.
- On the new geometry, the calibration-seeded `140 Hz` quiet-spot SPSA path still finds a strong short-lived pocket:
  - best evaluated candidate around `140 Hz / 0.07 / 251.85°`
  - best single evaluation about `17.09 dB` reduction versus local source-only control
  - confirmation mean about `17.54 dB`
- The same run still failed the short hold:
  - the final 2-second hold did not clear the script gate
  - the remaining issue is hold stability, not initial candidate discovery
- The earlier cross-family comparison still holds:
  - simulation separates the family poorly except that `padasip_rls` is clearly the weakest
  - realtime `builtin`, `nlms`, `rls`, and `ap` did not produce positive cancellation on the quick Mac hardware sweep
  - the path-aware tone branch beat hill-climb in its own benchmark, but it still amplified tone instead of cancelling it

## What Seems Non-Viable
- More tuning of realtime `nlms`, `rls`, or `ap` on the current Mac mic/speaker path. The quick hardware sweep was negative, and `rls` showed unstable weight growth.
- Treating the path-aware tone benchmark as the final quiet-spot solution. It is useful as a diagnostic branch, but it is not the winning path on this hardware.
- Reusing an old quiet-spot winner after the geometry changes. The 140 Hz candidate is geometry-specific.
- Expecting long-hold `6 dB for 10 s` success from search tweaks alone. The search can find strong short-lived pockets, but the long hold is still fragile.

## What Still Looks Plausible
- Calibration-seeded SPSA for `140 Hz` as the strongest quiet-spot branch so far, especially if the hold strategy is improved.
- A geometry or placement change if the goal is to turn the short-lived pocket into a durable pass.
- A stability-first hold strategy if the goal remains `6 dB for 10 s` on the current JBL / Mac / phone path.
- The shorter realtime benchmark as a negative control if we still need to rank runtime controllers, not solve the quiet-spot target.

## Current Constraint
- The current geometry can find short-lived improvement, but it does not hold a quiet spot for `10 s` reliably.
- The realtime hardware path is sensitive to run configuration; a longer sweep hung, while the short `2 s` / `44100 Hz` sweep completed.
- The new geometry is more realistic, but it does not by itself make the Mac anti-noise competitive enough to dominate the source at the phone mic.

## Algorithm Overview
- Realtime hardware sweep: run `noise_canceller.py --mode realtime` with `builtin`, `nlms`, `rls`, and `ap` on the same Mac mic/speaker pair.
- Tone path: run `run_mac_tone_benchmark.py` to compare baseline, hill-climb, and path-aware tone control.
- Quiet-spot path: run calibration-seeded SPSA with source/anti candidate search and a final hold segment.
- New geometry validation: use the same quiet-spot search path at `140 Hz` with the source moved farther away, then check whether the short-lived pocket survives the hold.

## Domain Terms
- `dBFS`: a digital level scale relative to full scale; negative values are normal.
- `estimated_reduction_db`: how much lower the measured signal got versus the baseline; positive is good.
- `path-aware`: a controller that uses a measured secondary-path impulse response to seed or filter tone control.
- `secondary path`: the speaker-to-mic acoustic path that the anti-noise must travel through.
- `SPSA`: a small-step search method that perturbs amplitude and phase and keeps the direction that improves the score.
- `quiet spot`: the position where cancellation should be strongest at the phone mic / listener proxy.
- `realtime`: the live broadband controller path in `noise_canceller.py`.

## Most Useful Next Experiments
1. If the goal is still the quiet spot, try one more hold/stability strategy on the same 5 m geometry.
2. If the goal is broader algorithm ranking, keep the realtime sweep short and treat it as a negative control.
3. If the goal is to recover a durable demo, try a geometry or placement change before more fine tuning.

## What To Change
- Keep the default output routing human-audible for sanity checks.
- Focus on hold stability before more optimizer tweaks.
- Treat realtime `rls` as a likely discard for this hardware path.
- Keep path-aware tone as a diagnostic branch, not the primary quiet-spot route.

## What Not To Spend Time On
- More long-hold tuning of realtime `nlms`, `rls`, or `ap` on the current Mac mic/speaker pair.
- More hill-climb tuning in the tone benchmark as a route to quiet-spot cancellation.
- Replaying stale quiet-spot candidates after device placement changes.

## Evidence Links
- [Simulation sweep note](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-02_06-34_algorithm_comparison_simulation_sweep.md)
- [Realtime hardware sweep note](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-02_06-37_realtime_algorithm_hardware_sweep.md)
- [Path-aware tone benchmark note](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-02_06-40_path_aware_tone_hardware_benchmark.md)
- [Quiet-spot SPSA comparison validation](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-02_06-55_quiet_spot_spsa_comparison_validation.md)
- [New-geometry authority check](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_06-20_new_geometry_authority_check.md)
- [Mac speaker audible tone check](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_06-27_mac_speaker_audible_tone_check.md)
- [New-geometry quiet-spot SPSA](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_06-34_new_geometry_quiet_spot_spsa.md)

## Notes
- This snapshot keeps the quiet-spot SPSA family separate from the realtime/tone comparison branches because it is the only branch that has produced a genuine short cancellation proof on the current JBL / Mac / phone setup.
- The harness now prefers a human-audible default output route, which removes a common source of false “no sound” diagnostics.
