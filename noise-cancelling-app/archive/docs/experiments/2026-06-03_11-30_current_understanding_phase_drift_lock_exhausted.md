# Current Understanding: phase-drift lock family on the live 140 Hz quiet spot

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-03 11:30 UTC`
- Scope: the live `140 Hz` quiet-spot SPSA path under controlled source phase drift on the current JBL / Mac / Android setup

## What We Know
- The source phase-drift path is real, but the current hold strategy is not robust enough to pass the `6 dB for 6 s` gate.
- The phone can see the JBL source only when the source is loud enough. With `source_amplitude=1.0`, the `140 Hz` source became measurable at the phone mic; with the earlier `0.16` amplitude, it did not.
- Four distinct phase-drift/hold variants were tried on the current setup:
  - `30 deg` phase drift at `0.1 Hz`: failed the gate, with `0.0 dB` tone reduction over the final hold and only `0.183 dB` RMS reduction.
  - `10 deg` phase drift at `0.05 Hz`: also failed the gate, with `-0.011 dB` tone reduction over the final hold.
  - Broader anti-tone search with widened amplitudes and adaptive rounds: failed the gate, ending around `-0.319 dB` tone reduction over the final hold.
  - Gentler phase drift at `5 deg` and `0.02 Hz`: still failed, with `-0.529 dB` tone reduction over the final hold.
- The latest short-segment lock variant was materially different from the earlier holds, but it still failed the full `6 s` gate. It surfaced strong local pockets, yet the final 6-second hold ended at `0.0 dB` tone reduction against interleaved control.
- The controller still finds local pockets during the search and relock phases, so the path is not dead in the narrow sense. The failure is in holding a useful reduction across the full 6-second window.
- The live chain remains healthy: `adb reverse` works, the phone heartbeat is connected, the mic meter is streaming, and the Mac can route audio to `MacBook Pro Speakers` while the JBL source is active on device `3`.

## What Seems Non-Viable
- Expecting the current `140 Hz` hold logic to survive even mild source phase drift without further structural change.
- Treating the original low source amplitude (`0.16`) as sufficient for this geometry. It was too weak to make the JBL source clearly visible at the phone.
- Assuming that short-lived SPSA pockets automatically translate into a `6 s` win.
- Assuming that widening the anti-tone amplitude search alone is enough to overcome phase drift in the current hold strategy.
- Assuming that making the phase drift gentler will, by itself, turn the current hold family into a durable `6 dB for 6 s` solution.
- Assuming that shortening the hold segment to `0.5 s` and relocking more often is enough to rescue the current hold family.

## What Still Looks Plausible
- A materially different stabilization strategy that is not just a slight variation on relock and phase-locking.
- A new branch that changes the lock logic enough to be meaningfully different from the current SPSA relock pattern.
- A geometry change or different physical arrangement, if a new strategy is not available.

## Current Constraint
- The current calibration-seeded SPSA hold is too brittle under source phase drift: it can find local improvements, but the aggregate `6 s` reduction still collapses even when the drift is made gentler and the hold segments are shortened.

## Algorithm Overview
- The run starts from a calibration-seeded `140 Hz` anti-tone.
- SPSA perturbs amplitude and phase to improve the phone-side score.
- The final hold is interleaved with source-only control and can use phase-locked relocking in shorter segments.
- Source phase drift is injected as a slow sinusoidal phase offset on the JBL source while the rest of the hardware chain stays fixed.

## Domain Terms
- `dBFS`: digital level relative to full scale; negative numbers are normal in these measurements.
- `quiet spot`: the phone-mic position where the anti-tone should cancel the source most strongly.
- `SPSA`: a small-step search that perturbs amplitude and phase and keeps the direction that improves the score.
- `phase drift`: a controlled change in the source tone’s phase over time, here implemented as a slow sinusoidal phase offset.
- `interleaved control`: alternating the candidate hold with a matching source-only window so the improvement is measured against a nearby baseline.
- `phase-locking`: adjusting the anti-tone phase based on the measured source phase before each hold segment.

## Most Useful Next Experiments
1. Try a materially different stabilization strategy, not just another relock cadence or drift setting.
2. If no new lock family is available, stop spending time on this exact phase-drift branch and treat it as non-viable for the current geometry.

## What To Change
- Keep the `140 Hz` base path only if a new stabilization strategy is ready to test.
- Preserve interleaved source-only control if another hold family is tried, so results remain comparable.
- Otherwise, switch the effort to a materially different controller or a geometry change.

## What Not To Spend Time On
- Replaying old candidate values from pre-drift runs.
- Treating the `0.16` source-amplitude configuration as representative of the current geometry.
- Repeating the exact same phase-drift settings without a search-space or control-strategy change.
- Adding more relock rounds or shorter relock windows as if that alone will fix the hold family.

## Evidence Links
- [Phase drift `30 deg` experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_10-03_phase_drift_140hz_hold.md)
- [Phase drift `10 deg` experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_10-11_phase_drift_140hz_smaller_drift_hold.md)
- [Broader anti search experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_10-17_phase_drift_140hz_broader_anti_search.md)
- [Gentle threshold experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_10-56_phase_drift_140hz_gentle_threshold.md)
- [Short segment lock experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_11-10_phase_drift_140hz_short_segment_lock.md)
- [Deterministic setup benchmark](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_09-52_deterministic_setup_benchmark.md)

## Notes
- The shorter-segment lock family changed the search trace, which showed that the controller can still react to the measured phase, but it did not change the end state.
- The evidence now says the current lock family is exhausted on this geometry unless a materially different control strategy is introduced.
