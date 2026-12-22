# Current Understanding: phase-drift robustness on the live 140 Hz quiet spot

## Snapshot
- Status: `active`
- Last updated: `2026-06-03 10:16 UTC`
- Scope: the live `140 Hz` quiet-spot SPSA path under controlled source phase drift on the current JBL / Mac / Android setup

## What We Know
- The source phase-drift path is real, but the current hold strategy is not yet robust enough to pass the `6 dB for 6 s` gate.
- The phone can see the JBL source only when the source is loud enough. With `source_amplitude=1.0`, the `140 Hz` source became clearly measurable at the phone mic; with the earlier `0.16` amplitude, it did not.
- Two phase-drift experiments were run on the current setup:
  - `30 deg` phase drift at `0.1 Hz`: failed the gate, with `0.0 dB` tone reduction over the final hold and only `0.183 dB` RMS reduction.
  - `10 deg` phase drift at `0.05 Hz`: also failed the gate, with `-0.011 dB` tone reduction over the final hold.
- A broader anti-tone search with widened amplitudes and adaptive rounds also failed the gate. It found short-lived local pockets, but the final 6-second hold still landed at about `-0.319 dB` tone reduction.
- A gentler phase-drift threshold test also failed. Even with only `5 deg` drift at `0.02 Hz`, the final 6-second hold ended at about `-0.529 dB` tone reduction, so the issue is not just an overly aggressive drift setting.
- The controller still finds local pockets during the search and relock phases, so the path is not dead. The failure is in holding a useful reduction across the full 6-second window.
- The live chain remains healthy: `adb reverse` works, the phone heartbeat is connected, the mic meter is streaming, and the Mac can route audio to `MacBook Pro Speakers` while the JBL source is active on device `3`.

## What Seems Non-Viable
- Expecting the current `140 Hz` hold logic to survive even mild source phase drift without any further adaptation in the hold stage.
- Treating the original low source amplitude (`0.16`) as sufficient for this geometry. It was too weak to make the JBL source clearly visible at the phone.
- Assuming that short-lived SPSA pockets automatically translate into a 6-second win.
- Assuming that simply widening the anti-tone amplitude search is enough to overcome phase drift in the current hold strategy.
- Assuming that making the phase drift gentler will, by itself, turn the current hold family into a durable `6 dB for 6 s` solution.

## What Still Looks Plausible
- A different stabilization strategy that tracks source phase more continuously during the hold, rather than only relocking in one-second chunks.
- A materially different stabilization strategy that is not just a slight variation on relock and phase-locking.
- A new branch that changes the lock logic enough to be meaningfully different from the current SPSA relock pattern.

## Current Constraint
- The current calibration-seeded SPSA hold is too brittle under source phase drift: it can find local improvements, but the aggregate 6-second reduction still collapses even when the drift is made gentler.

## Algorithm Overview
- The run starts from a calibration-seeded `140 Hz` anti-tone.
- SPSA perturbs amplitude and phase to improve the phone-side score.
- The final hold is interleaved with source-only control and uses 1-second phase-locked segments.
- Source phase drift is injected as a slow sinusoidal phase offset on the JBL source while the rest of the hardware chain stays fixed.

## Domain Terms
- `dBFS`: digital level relative to full scale; negative numbers are normal in these measurements.
- `quiet spot`: the phone-mic position where the anti-tone should cancel the source most strongly.
- `SPSA`: a small-step search that perturbs amplitude and phase and keeps the direction that improves the score.
- `phase drift`: a controlled change in the source tone’s phase over time, here implemented as a slow sinusoidal phase offset.
- `interleaved control`: alternating the candidate hold with a matching source-only window so the improvement is measured against a nearby baseline.
- `phase-locking`: adjusting the anti-tone phase based on the measured source phase before each hold segment.

## Most Useful Next Experiments
1. Try a materially different stabilization strategy, not just a wider search or a gentler drift.
2. If there is no new hold family, stop spending time on this exact phase-drift branch and treat it as non-viable for the current geometry.

## What To Change
- Keep the `140 Hz` base path, but expand the amplitude search range if the next phase-drift run is still weak.
- Preserve interleaved source-only control so the hold result stays comparable.
- Consider more aggressive phase tracking during the hold if the broader amplitude search does not solve it.

## What Not To Spend Time On
- Replaying old candidate values from pre-drift runs.
- Treating the `0.16` source-amplitude configuration as representative of the current geometry.
- Repeating the exact same phase-drift settings without a search-space change.

## Evidence Links
- [Phase drift `30 deg` experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_10-03_phase_drift_140hz_hold.md)
- [Phase drift `10 deg` experiment](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_10-11_phase_drift_140hz_smaller_drift_hold.md)
- [Deterministic setup benchmark](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-03_09-52_deterministic_setup_benchmark.md)

## Notes
- The smaller-drift run was closer to useful than the larger-drift run, but neither crossed the `6 dB for 6 s` threshold.
- The controller is not obviously broken; it is just not stable enough yet under phase drift in the current geometry.
