# Current Understanding: ANC algorithm comparison

## Snapshot
- Status: `active`
- Last updated: `2026-06-02 07:04 UTC`
- Scope: comparison of the repo-native realtime controller, `padasip`-backed realtime controllers, the path-aware tone branch, and the calibration-seeded quiet-spot SPSA path

## What We Know
- The simulation-capable family separates poorly except for `padasip_rls`, which is clearly the worst on the existing benchmark scenario sets.
- In the short simulation sweep, `builtin`, `padasip_nlms`, and `padasip_ap` clustered together on the composite score, while `padasip_rls` fell behind by a wide margin.
- The short realtime hardware sweep on `MacBook Pro Microphone` / `MacBook Pro Speakers` at `44100 Hz` and `2 s` showed no positive cancellation for any variant:
  - `builtin`: `-2.49 dB`
  - `nlms`: `-11.66 dB`
  - `rls`: `-2.59 dB` with huge weight growth
  - `ap`: `-6.86 dB`
- The short tone benchmark at `120 Hz` showed that `path_aware` beat `hillclimb` on every repeat, but both amplified the tone instead of cancelling it. Mean `path_aware_vs_hillclimb_db` was about `+1.07 dB`, but `passes_target=false` and `path_aware_safe=false`.
- The calibration-seeded quiet-spot SPSA path still remains the only branch that has produced a real short cancellation proof on the current JBL / Mac / Android setup, but the latest comparison validation run did not reproduce a stable short-hold pass:
  - best short-lived candidate around `140 Hz / 0.08 / 299.85°`
  - `2.76 dB` best score
  - confirmed mean near `0 dB`
  - final `2 s` hold failed the `3 dB for 2 s` gate

## What Seems Non-Viable
- More tuning of realtime `nlms`, `rls`, or `ap` on the current Mac mic/speaker path. The short sweep was already negative, and `rls` showed unstable weight growth.
- Treating the path-aware tone benchmark as the quiet-spot solution. It is a useful diagnostic branch, but it still amplifies tone on this setup.
- Reusing the old quiet-spot winner after geometry changes. The previous `140 Hz` candidate is geometry-specific and no longer portable.
- Expecting long-hold `6 dB for 10 s` success from search tweaks alone. Hold-lock variants helped search quality, but not long-hold stability.

## What Still Looks Plausible
- Calibration-seeded SPSA for `140 Hz`, but only as a refinement layer, not the full solution.
- A geometry or placement change that increases source visibility and anti-noise authority.
- A stability-first hold strategy if the goal remains `6 dB for 10 s` on the current JBL / Mac / phone path.
- A shorter, more constrained realtime benchmark if the goal is only to keep ranking runtime controllers and not to solve the quiet-spot target.

## Current Constraint
- The current geometry can find short-lived improvement, but it does not hold a quiet spot for `10 s` reliably.
- The realtime hardware path is sensitive to run configuration; a longer sweep hung, while the shorter `2 s` / `44100 Hz` sweep completed.
- The quiet-spot path can still produce a promising short-lived candidate, but the final hold remains fragile.

## Algorithm Overview
- Simulation: compare the repo-native adaptive controller against the `padasip_*` variants over the existing benchmark scenario sets.
- Hardware realtime: run `noise_canceller.py --mode realtime` with `builtin`, `nlms`, `rls`, and `ap` on the same Mac mic/speaker pair.
- Tone path: run `run_mac_tone_benchmark.py` to compare baseline, hill-climb, and path-aware tone control.
- Quiet-spot path: run calibration-seeded SPSA with source/anti candidate search and a final hold segment.

## Domain Terms
- `dBFS`: a digital level scale relative to full scale; negative values are normal.
- `estimated_reduction_db`: how much lower the measured signal got versus the baseline; positive is good.
- `path-aware`: a controller that uses a measured secondary-path impulse response to seed or filter tone control.
- `secondary path`: the speaker-to-mic acoustic path that the anti-noise must travel through.
- `SPSA`: a small-step search method that perturbs amplitude and phase and keeps the direction that improves the score.
- `quiet spot`: the position where cancellation should be strongest at the phone mic / listener proxy.
- `realtime`: the live broadband controller path in `noise_canceller.py`.

## Most Useful Next Experiments
1. Continue the quiet-spot line only if there is a concrete stability or geometry change to test.
2. If another realtime comparison is needed, keep it short and use the `2 s` / `44100 Hz` configuration that actually completes.
3. If the goal is still the `140 Hz` quiet spot, test a placement change before more fine tuning.

## What To Change
- Focus on stability and geometry before more optimizer tweaks.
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
- [Quick hardware diagnostic](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-02_06-19_hardware_sound_phone_diagnostic.md)
- [Calibration-seeded SPSA current understanding](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_08-16_current_understanding_jbl_quiet_spot_hold_guard.md)

## Notes
- This snapshot intentionally treats the quiet-spot SPSA family separately from the realtime/tone comparison branches because it is the only branch that has produced a genuine short cancellation proof on the current JBL / Mac / phone setup.
- The realtime sweep results are only trustworthy at the shorter `2 s` / `44100 Hz` configuration that completed on this host.
