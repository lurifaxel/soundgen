# Current Understanding: JBL Quiet-Spot Phase Telemetry

## Status
- `current`
- Snapshot time: 2026-05-29:06-58-00

## Active Goal
1. Build calibration-seeded SPSA
2. Use it to improve 140 Hz amplitude/phase from the calibrated seed.

## What We Know
- Calibration-seeded SPSA is real and useful: it can find short-lived positive `140 Hz` candidates from the calibrated seed.
- The current JBL/MacBook/LG_H870 geometry still does not hold a `6 dB for 10 s` quiet spot.
- Short-lived candidates around `140 Hz` can reach roughly `3-5 dB` reduction, but the long hold collapses toward control.
- Raw phone phase telemetry is not stable enough to be used as the sole long-hold stabilizer.
- Re-anchoring the hold phase every segment did not improve the final `10 s` result.
- Adding a tiny SPSA relock between hold segments also did not improve the final `10 s` result.
- The phone authority diagnostic still says the Mac anti path has enough level to matter, so the limiter is not simply “no anti-noise authority at all.”

## What Seems Non-Viable
- Fixed-bias phase lock by itself.
- Segment-by-segment raw phase re-anchoring by itself.
- Segment-by-segment phase re-anchoring plus a tiny relock by itself.
- More search tuning on the same geometry without changing the control strategy.

## What Remains Plausible
- A different long-hold controller that uses phone feedback more intelligently than raw phase re-anchoring.
- A better way to measure or represent the tone-bin feedback so the controller sees a stable error signal.
- A geometry or placement change if the current arrangement keeps collapsing during the hold.
- A strategy that emphasizes stability of the quiet spot, not just the peak candidate.

## Algorithm Overview
- The current search path is calibration-seeded SPSA over amplitude and phase.
- The phone provides low-frequency magnitude, confidence, stability, clipping, and phase telemetry.
- The controller scores candidates from interleaved source-only control and anti-noise runs.
- Final hold logic can now phase-anchor per segment and optionally relock, but those variants have not solved the long hold.

## Domain Terms
- `dBFS`: digital level relative to full scale; useful for comparing runs, not room loudness.
- `authority`: how much the Mac anti path can compete with the JBL source at the phone mic.
- `phase lock`: adjusting anti-tone phase based on measured source phase.
- `SPSA`: a small-step search method that perturbs amplitude and phase and keeps the direction that improves the score.
- `quiet spot`: the microphone/listener position where cancellation should be strongest.
- `secondary path`: the acoustic path from Mac speaker to phone mic.

## Best Current Interpretation
- The system can search the right neighborhood and sometimes find a good short-lived point.
- The missing piece is durable stability under the current geometry, not candidate discovery.

## Likely Next Experiment
- Try a new long-hold controller or a changed geometry before spending more time on raw phase re-anchoring.

