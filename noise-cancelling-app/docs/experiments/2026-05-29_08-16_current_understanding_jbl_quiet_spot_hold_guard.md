# Current Understanding: JBL Quiet-Spot Hold Guard

## Snapshot
- Status: `active`
- Last updated: 2026-05-29 08:16 UTC
- Scope: the current JBL Flip 5 -> MacBook Pro speakers -> LG_H870 quiet-spot search work around `140 Hz`, including tone-first scoring and best-so-far hold guarding

## What We Know
- Calibration-seeded SPSA is real and useful: it can find short-lived positive `140 Hz` candidates from the calibrated seed.
- Tone-first candidate ranking is aligned with the objective and improves the short-lived search surface, but it does not solve the long-hold problem by itself.
- A best-so-far hold guard can keep a stronger local hold candidate alive across segments and can surface locally stronger relock probes.
- In the current geometry, the final `10 s` hold still collapses back to control: the latest completed run ended at `0.0 dB` tone reduction and `0.0 dB` RMS reduction.
- The phone authority diagnostic still says the Mac anti path has enough level to matter, so the limiter is not simply “no anti-noise authority at all.”
- The hold and relock path is fragile: some segments show very strong local reductions, but the aggregate does not hold them consistently for the full `10 s`.

## What Seems Non-Viable
- Fixed-bias phase lock by itself.
- Segment-by-segment raw phase re-anchoring by itself.
- Segment-by-segment phase re-anchoring plus tiny relock by itself.
- Stronger local relock alone as a stability fix.
- Faster relock scoring alone as a stability fix.
- Tone-first scoring alone as a stability fix.
- Best-so-far overwrite prevention alone as a stability fix.
- More search tuning on the same geometry without changing the control strategy or placement.

## What Still Looks Plausible
- A different long-hold controller that uses phone feedback more intelligently than raw phase re-anchoring.
- A better way to measure or represent the tone-bin feedback so the controller sees a stable error signal.
- A geometry or placement change if the current arrangement keeps collapsing during the hold.
- A strategy that emphasizes stability of the quiet spot, not just the peak candidate.
- Using the faster relock score window and best-so-far guard as search helpers while another stabilizer is developed.

## Current Constraint
- The main physical/procedural limitation is long-hold stability in the current JBL/MacBook/LG_H870 geometry. The controller can find promising short-lived points, but it cannot keep them for the full `10 s` gate.

## Algorithm Overview
- The current search path is calibration-seeded SPSA over amplitude and phase.
- The phone provides low-frequency magnitude, confidence, stability, clipping, and phase telemetry.
- The controller scores candidates from interleaved source-only control and anti-noise runs.
- Final hold logic now tone-locks per segment, can relock, uses a shorter relock score window, and keeps the best hold candidate seen so far, but those variants still have not solved the long hold.

## Domain Terms
- `dBFS`: digital level relative to full scale; useful for comparing runs, not room loudness.
- `authority`: how much the Mac anti path can compete with the JBL source at the phone mic.
- `phase lock`: adjusting anti-tone phase based on measured source phase.
- `SPSA`: a small-step search method that perturbs amplitude and phase and keeps the direction that improves the score.
- `quiet spot`: the microphone/listener position where cancellation should be strongest.
- `secondary path`: the acoustic path from Mac speaker to phone mic.
- `best-so-far hold guard`: a rule that keeps the strongest hold candidate seen so far instead of letting later relock rounds overwrite it.

## Most Useful Next Experiments
- Try a different long-hold controller or stabilization strategy on `140 Hz`.
- Keep the tone-first scoring and best-so-far guard as search helpers, but do not expect them to solve the hold by themselves.
- If the controller still collapses, test whether a small geometry or placement change improves hold stability.

## What To Change
- Stabilization logic, not just search speed.
- Possibly the relative placement of the JBL, Mac, and phone if the hold keeps collapsing in the same pattern.

## What Not To Spend Time On
- More overwrite-prevention tuning that only tweaks relock rounds or score window size.
- Raw phase re-anchoring as the main answer.
- More blind search on the same geometry without a new stabilization idea.

## Evidence Links
- [2026-05-29_07-26_tone_first_scoring_140hz_hold.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_07-26_tone_first_scoring_140hz_hold.md)
- [2026-05-29_07-39_best_so_far_hold_guard_140hz.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_07-39_best_so_far_hold_guard_140hz.md)
- [2026-05-29_07-57_best_so_far_hold_guard_140hz_final_retry.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_07-57_best_so_far_hold_guard_140hz_final_retry.md)
- [2026-05-29_08-07_best_so_far_hold_guard_140hz_complete_retry.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-05-29_08-07_best_so_far_hold_guard_140hz_complete_retry.md)

## Notes
- The most recent completed run produced several strong local hold probes, but the 10-second aggregate still ended at control.
- The guard is useful as a local-search stabilizer, not as a proof that the current geometry can yet reach `6 dB for 10 s`.
