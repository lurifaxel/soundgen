# Current Understanding: JBL quiet-spot search after calibration

## Snapshot
- Status: `active`
- Last updated: `2026-05-28 18:53 UTC`
- Scope: current understanding of the JBL Flip 5 / MacBook / Android phone quiet-spot work after telemetry-guided search and secondary-path calibration

## What We Know
- The phone telemetry path is now useful for low-frequency ANC work, not just for generic RMS logging. It reports a dominant low-frequency estimate, richer low-frequency telemetry, top candidates, band magnitudes, clipping, and stability.
- The telemetry only appears reliably when the phone server is running the updated code. A stale server can hide the new telemetry fields or reject the newer mic-meter commands.
- The phone and Mac measurement chain is healthy on the current setup:
  - the LG H870 phone mic can clearly see the JBL `140 Hz` source tone
  - the Mac anti-noise speaker also reaches the phone mic with measurable authority
- The source/anti-source path is still geometry-sensitive. Moving the Mac, JBL Flip 5, or phone can invalidate a previously useful anti-tone candidate.
- A fresh secondary-path probe succeeded and produced a usable `secondary_path_ir.npy` plus `secondary_path_report.json`.
- Feeding that calibration into the quiet-spot search helped exploration, but it did not produce a durable win.
- The best calibrated run briefly found strong local improvements in the `140 Hz` neighborhood, including a candidate that looked good in the adaptive sweep, but the final validated result still missed the goal.
- The calibrated quiet-spot experiment ended with:
  - best confirmed candidate: `150 Hz / 0.06 / 0°`
  - best confirmed mean reduction over confirmation repeats: `1.21 dB`
  - final 10-second hold: `-2.04 dB` versus local source-only control
  - success gate: failed
- The `140 Hz` neighborhood remains the right place to search, but the winning settings are not stable enough yet to survive confirmation and a 10-second hold.

## What Seems Non-Viable
- Pure RMS-only ranking for candidate selection.
- Replaying a stale quiet-spot candidate after the geometry changes.
- Expecting the current geometry to hit `6 dB for 10 s` by blind search tuning alone.
- Treating the secondary-path seed as proof that the geometry is solved. It helps exploration, but it is not enough by itself.
- Spending more time on phone GUI reshaping instead of algorithm/control work.

## What Still Looks Plausible
- A better calibration model that produces a more accurate initial phase/amplitude seed.
- A controller or search loop that can hold a promising candidate more stably once it lands.
- A telemetry-guided adaptive controller that uses the phone feedback signal more directly than the current grid/refinement flow.
- A small placement or source-level change that improves authority enough for the same algorithm to become durable.
- Generalizing the method to another low-frequency tone after the `140 Hz` path is stabilized.

## Current Constraint
- The current JBL/MacBook/LG_H870 geometry does not yet provide enough stable cancellation authority to maintain `6 dB for 10 s`, even though it can sometimes produce short-lived multi-dB candidates.

## Algorithm Overview
- Warm the JBL source and collect a source-only baseline.
- Use the phone mic heartbeat as the measurement signal.
- Rank candidate anti-tones using the phone’s low-frequency telemetry plus local source-only controls.
- Optionally seed the initial candidate from a measured secondary-path IR.
- Run a grid search and adaptive refinement around the best candidate.
- Confirm the top candidates with repeated measurements.
- Hold the best candidate for a 10-second validation window.

## Domain Terms
- `JBL Flip 5`: the Bluetooth speaker used as the noise source.
- `MacBook anti-noise`: the Mac speaker used to play the cancellation tone.
- `phone heartbeat`: the status JSON the phone app posts back to the Mac server.
- `low_frequency_estimate`: the phone’s dominant low-frequency bin estimate.
- `low_frequency_telemetry`: the richer phone feedback object with candidate bins, band levels, clipping, and stability.
- `secondary-path IR`: a measured impulse response showing how Mac output reaches the phone mic.
- `priority_score`: the search ranking signal used to choose candidates.
- `interleave_control`: a source-only control measurement taken next to each candidate.
- `local control`: the nearby source-only baseline used to compare a candidate against its own control window.
- `dBFS`: a relative digital audio level, not calibrated room loudness.

## Most Useful Next Experiments
- Improve the calibration/seed model so the initial candidate lands closer to the durable solution.
- Try a hold-focused controller or refinement method that explicitly optimizes staying stable for `10 s`, not just finding a low point briefly.
- If the algorithm still stalls, test a small geometry change or source-level adjustment rather than more blind search.

## What To Change
- Keep telemetry-guided ranking and interleaved control.
- Keep the secondary-path probe as a prerequisite tool.
- Improve how the seed candidate is derived from the calibration artifact.
- Add stronger stability logic so brief wins do not get promoted too early.

## What Not To Spend Time On
- Stale replay candidates.
- RMS-only ranking.
- More phone GUI reshaping.
- Blindly broadening the search grid without improving calibration or hold stability.
- Treating one short-lived multi-dB pass as proof of success.

## Evidence Links
- [2026-05-28_17-44_phone_telemetry_enhancement_check.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-44_phone_telemetry_enhancement_check.md)
- [2026-05-28_17-52_telemetry_guided_quiet_spot_rerun.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-52_telemetry_guided_quiet_spot_rerun.md)
- [2026-05-28_17-59_telemetry_guided_quiet_spot_interleaved_control_rerun.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_17-59_telemetry_guided_quiet_spot_interleaved_control_rerun.md)
- [2026-05-28_18-06_secondary_path_calibrated_quiet_spot_seed.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-28_18-06_secondary_path_calibrated_quiet_spot_seed.md)

## Notes
- The calibrated seed moved the search in the right general direction, but the final answer still appears to be limited by geometry and stability, not just by search initialization.
- `140 Hz` remains the best target neighborhood, but the current system still needs better durability before it can be called a passing proof.
