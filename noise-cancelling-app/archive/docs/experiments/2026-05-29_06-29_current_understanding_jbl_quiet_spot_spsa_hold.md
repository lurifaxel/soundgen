# Current Understanding: JBL quiet spot SPSA hold behavior

## Snapshot
- Status: `needs-geometry-change`
- Last updated: `2026-05-29 06:29 UTC`
- Scope: current JBL Flip 5 -> MacBook Pro speakers -> Android LG phone quiet-spot experiments around `140 Hz`

## What We Know
- The phone telemetry path is useful and stable enough to guide search. It reports `low_frequency_telemetry`, tone magnitude, confidence, stability, clipping, and band levels.
- Calibration-seeded SPSA can find a better short-lived `140 Hz` candidate than the raw seed. The best short proof was about `4.09 dB` over `2 s` in earlier runs.
- The best long-hold candidate has never reached the real target. Recent long-hold runs clustered around `0.96 dB` to `1.06 dB` over `10 s`.
- The JBL source and Mac anti-noise path are both visible at the phone mic during diagnostics, so the chain is alive. The issue is not a dead audio path.
- The current geometry can produce local improvements but does not hold them reliably across a full `10 s` window.

## What Seems Non-Viable
- Candidate replay from older runs is not durable after the Mac, JBL, or phone move. The secondary path changes and stale phase/amplitude settings stop working.
- Tone-heavy candidate ranking is not enough. It can pick a candidate that looks good on tone telemetry but still fails the real reduction gate.
- A single mid-hold relock did not rescue the long hold.
- Splitting the hold into `2 s` segments with relock between each only reached about `0.96 dB`.
- Splitting the hold into `1 s` segments with two relock rounds between segments only reached about `1.06 dB`.

## What Still Looks Plausible
- A better stabilization strategy inside the hold phase, if it can adapt faster than the current relock cadence.
- A different geometry or placement for the JBL, Mac, or phone that gives more authority and less drift.
- A richer adaptive controller that is not just SPSA between hold segments, but continuously tracks the quiet spot.
- A future generalization to another tone, but only after the `140 Hz` hold is durable.

## Current Constraint
- The main blocker is long-hold stability in the current geometry. The controller can find positive short-lived reductions, but it cannot keep them near `6 dB` for `10 s`.

## Algorithm Overview
- Current search starts from a secondary-path calibration seed, runs calibration-seeded SPSA, ranks candidates using actual reduction first, then confirms the best candidate, then tries to hold it in short segments with micro-relock rounds between segments.

## Domain Terms
- `JBL Flip 5`: the Bluetooth speaker used as the noise source.
- `MacBook anti-noise`: the MacBook speaker output used to try to cancel the source.
- `Phone mic`: the Android LG phone microphone used as the feedback sensor.
- `dBFS`: digital signal level relative to full scale, not calibrated room loudness.
- `Quiet spot`: the point where anti-noise lowers the measured signal at the phone mic.
- `SPSA`: a small-step adaptive search that nudges amplitude and phase based on measured feedback.
- `Secondary path`: how the Mac speaker sound reaches the phone mic through the real room and geometry.

## Most Useful Next Experiments
- Try a different stabilization strategy inside the hold phase that adapts continuously instead of only at segment boundaries.
- Change the physical geometry of the JBL, MacBook, or phone and rerun the same calibration-seeded SPSA path.
- Re-measure the secondary path after any geometry change before trusting a candidate.

## What To Change
- Geometry and placement are the most likely useful lever.
- If the geometry stays fixed, the controller needs a stronger long-hold lock/backoff strategy than the current micro-relock loop.

## What Not To Spend Time On
- Replaying old candidate phase/amplitude values after the setup moves.
- More tone-heavy ranking without a stronger hold strategy.
- More segmentation variants by themselves; the evidence says they do not get close enough.

## Evidence Links
- [2026-05-29_05-44_calibration_seeded_spsa_140hz.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-44_calibration_seeded_spsa_140hz.md)
- [2026-05-29_05-52_calibration_seeded_spsa_refine_140hz.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-52_calibration_seeded_spsa_refine_140hz.md)
- [2026-05-29_05-55_spsa_140hz_long_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_05-55_spsa_140hz_long_hold.md)
- [2026-05-29_06-02_reduction_first_spsa_140hz_long_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-02_reduction_first_spsa_140hz_long_hold.md)
- [2026-05-29_06-07_hold_lock_spsa_140hz_long_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-07_hold_lock_spsa_140hz_long_hold.md)
- [2026-05-29_06-14_hold_segment_spsa_140hz_long_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-14_hold_segment_spsa_140hz_long_hold.md)
- [2026-05-29_06-22_hold_tracker_spsa_140hz_long_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-22_hold_tracker_spsa_140hz_long_hold.md)

## Notes
- The current objective is still active, but the long-hold evidence is increasingly pointing to geometry and stabilization as the limits.
