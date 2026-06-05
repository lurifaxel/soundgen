# Current Understanding: 180 Hz tracker gate and authority tuning

## Snapshot
- Status: `active`
- Last updated: `2026-06-05 07:33 UTC`
- Scope: current JBL Flip 5 / MacBook Pro Speakers / phone-mic quiet-spot work around `180 Hz`

## What We Know
- The raw-scored `180 Hz` candidate is repeatable, so the candidate itself is not the main limiting factor.
- A confidence-gated predictive tracker can improve the hold relative to the fully collapsing predictive runs, but it still does not produce a stable quiet spot.
- The best gated predictive hold improved from the earlier negative predictive collapse to a small positive tone reduction, but it still failed the `10 s` gate.
- The fixed-hold interleaved comparison remains stronger than the gated predictive hold, which means the tracker is still dragging the candidate away from a better stationary solution.
- The final-hold raw capture now completes when the timeout is long enough, so the report can be trusted as a full artifact set instead of a partial upload snapshot.
- The interleaved fixed-hold path can still leave the final raw-capture artifact incomplete even when the telemetry result is strong, so the capture lifecycle is a separate concern from the hold score.

## What Seems Non-Viable
- More sweep breadth is not the main fix.
- Pure telemetry-driven hold scoring is still too coarse.
- Aggressive continuous tracking without better authority balance still hurts this geometry.
- A shorter raw-capture wait is not acceptable for the final hold because it can leave the report pointing at incomplete WAV artifacts.
- Interleaved source-only control plus candidate raw-capture can still fail to complete cleanly, so the next trustworthy raw-audio comparison may need a different capture shape.

## What Still Looks Plausible
- Smaller or rarer tracker updates around the repeatable candidate.
- Better authority balancing so the Mac anti-tone is not overdriven relative to the source.
- A fixed-hold-first approach, with tracking only as a small correction layer.

## Current Constraint
- The current limiter is tracker stability and authority balance during the hold, not candidate discovery.

## Algorithm Overview
- The current flow finds a raw-scored `180 Hz` candidate, confirms repeatability, and then tries to hold it with bounded predictive tracking.

## Domain Terms
- `tracker gate`: a confidence threshold that prevents low-confidence updates.
- `authority`: whether the anti-tone is strong enough at the phone mic to matter.
- `fixed-hold`: a hold run that keeps the candidate unchanged.
- `predictive hold`: a hold run that allows the tracker to keep adjusting the candidate.

## Evidence Links
- [Tracker-gate handoff note](./2026-06-05_07-25_180hz_tracker_gate_handoff.md)
- [Interleaved fixed-hold comparison note](./2026-06-05_07-18_180hz_interleaved_fixed_hold_comparison.md)
- [Repeatability gate note](./2026-06-05_07-10_180hz_repeatability_gate_and_hold.md)

## Notes
- The gated tracker is better than the earlier fully collapsing predictor, but it is still worse than the fixed-hold comparison.
- The raw-score candidate path remains the best baseline for further tuning.
- The timeout fix makes the final-hold evidence complete enough to use as the new baseline.
- The interleaved fixed-hold baseline still needs a more reliable raw-capture shape before it can be treated as the definitive raw-audio baseline.
