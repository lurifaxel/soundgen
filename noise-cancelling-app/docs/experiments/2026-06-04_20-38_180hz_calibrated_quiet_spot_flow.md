# Current Goal: 180 Hz calibrated quiet-spot flow

## Previous Goal
- The previous active goal was the `180 Hz` complex-step controller promotion.
- Outcome: `completed`
- Status: the live tracker now uses complex-step normalization, the replay test pins the best variant, and the full test suite passes.

## Active Goal
1. Build a bounded `180 Hz` secondary-path diagnostic for the current JBL/Mac/phone geometry.
2. Use software-only iteration over the captured WAVs to choose the best secondary-path estimator and direct anti-tone candidate.
3. Validate the computed anti-tone in a short hardware run before turning on tracker logic.
4. Repeat the best calibrated candidate five times and measure repeatability.
5. Hand off to complex-step normalization as a small tracker around the calibrated candidate.
6. Run a `10 s` hold with the calibrated candidate plus bounded tracking.

## Current Success Criterion
- The flow either proves repeatable `180 Hz` cancellation in this geometry, or it identifies the first sub-goal that blocks progress with artifacts and a documented failure reason.

## Status Update
- Outcome: `planned`
- Result: the next work should focus on calibration, software-only estimator selection, and then a short validation path.
