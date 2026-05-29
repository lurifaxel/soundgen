# Current Understanding: JBL Quiet-Spot Fast Relock

## Snapshot
- Status: `active`
- Last updated: 2026-05-29 07:23 UTC
- Scope: the current JBL Flip 5 -> MacBook Pro speakers -> LG_H870 quiet-spot search work around `140 Hz`

## What We Know
- Calibration-seeded SPSA is real and useful: it can find short-lived positive `140 Hz` candidates from the calibrated seed.
- The current JBL/MacBook/LG_H870 geometry still does not hold a `6 dB for 10 s` quiet spot.
- Short-lived candidates around `140 Hz` can reach roughly `3-8 dB` reduction, but the long hold collapses toward control.
- A shorter inner-loop relock score window improves the local relock surface and can surface stronger short-lived candidates, including an `8.10 dB` peak, but it still does not hold for `10 s`.
- The phone authority diagnostic still says the Mac anti path has enough level to matter, so the limiter is not simply “no anti-noise authority at all.”

## What Seems Non-Viable
- Fixed-bias phase lock by itself.
- Segment-by-segment raw phase re-anchoring by itself.
- Segment-by-segment phase re-anchoring plus a tiny relock by itself.
- Stronger local relock alone as a stability fix.
- Faster relock scoring alone as a stability fix.
- More search tuning on the same geometry without changing the control strategy or placement.

## What Still Looks Plausible
- A different long-hold controller that uses phone feedback more intelligently than raw phase re-anchoring.
- A better way to measure or represent the tone-bin feedback so the controller sees a stable error signal.
- A geometry or placement change if the current arrangement keeps collapsing during the hold.
- A strategy that emphasizes stability of the quiet spot, not just the peak candidate.
- Using the faster relock score window as a search helper while another stabilizer is developed.

## Current Constraint
- The main physical/procedural limitation is long-hold stability in the current JBL/MacBook/LG_H870 geometry. The controller can find promising short-lived points, but it cannot keep them for the full `10 s` gate.

## Algorithm Overview
- The current search path is calibration-seeded SPSA over amplitude and phase.
- The phone provides low-frequency magnitude, confidence, stability, clipping, and phase telemetry.
- The controller scores candidates from interleaved source-only control and anti-noise runs.
- Final hold logic can phase-anchor per segment, optionally relock, and now use a shorter relock score window, but those variants have not solved the long hold.

## Domain Terms
- `dBFS`: digital level relative to full scale; useful for comparing runs, not room loudness.
- `authority`: how much the Mac anti path can compete with the JBL source at the phone mic.
- `phase lock`: adjusting anti-tone phase based on measured source phase.
- `SPSA`: a small-step search method that perturbs amplitude and phase and keeps the direction that improves the score.
- `quiet spot`: the microphone/listener position where cancellation should be strongest.
- `secondary path`: the acoustic path from Mac speaker to phone mic.

## Most Useful Next Experiments
- Try a different long-hold controller or stabilization strategy on `140 Hz`.
- Keep the faster relock score window as a search helper, but do not expect it to solve the hold by itself.
- If the controller still collapses, test whether a small geometry or placement change improves hold stability.

## What To Change
- Stabilization logic, not just search speed.
- Possibly the relative placement of the JBL, Mac, and phone if the hold keeps collapsing in the same pattern.

## What Not To Spend Time On
- More hold-lock tuning that only changes relock rounds or score window size.
- Raw phase re-anchoring as the main answer.
- More blind search on the same geometry without a new stabilization idea.

## Evidence Links
- [2026-05-29_06-48_live_phase_tracking_140hz_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-48_live_phase_tracking_140hz_hold.md)
- [2026-05-29_06-53_live_phase_tracking_plus_relock_140hz_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-53_live_phase_tracking_plus_relock_140hz_hold.md)
- [2026-05-29_06-58_current_understanding_jbl_quiet_spot_phase_telemetry.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_06-58_current_understanding_jbl_quiet_spot_phase_telemetry.md)
- [2026-05-29_07-00_stronger_relock_140hz_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_07-00_stronger_relock_140hz_hold.md)
- [2026-05-29_07-13_fast_relock_140hz_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_07-13_fast_relock_140hz_hold.md)

## Notes
- The short-hold and long-hold behavior now looks consistent: the controller can find promising short-lived local points, but the long hold still decays back toward control.
- The faster relock score window should be treated as a search accelerator, not a proof of long-hold stability.
