# Current Goal: Thresholded 180 Hz software iteration with rare hardware validation

## Previous Goal
- The previous active goal was to improve the 180 Hz hold path with software-only iteration on the confirmed JBL Flip 6 geometry.
- Outcome: `completed`
- Status: the geometry and hardware chain were confirmed live, so the next step is to optimize the hold path without redoing diagnostics on every small tweak.

## Active Goal
1. Keep the current `JBL Flip 6` / MacBook / phone geometry fixed.
2. Iterate on the 180 Hz controller, estimator, and tracker using saved artifacts first.
3. Treat a materially better software result as the trigger for one live hardware validation.
4. Keep hardware checks rare, and only repeat them when the geometry changes, the app state drifts, or software shows a meaningful improvement.

## Current Success Criterion
- A software-improved `180 Hz` candidate that is worth a live check by clearing the improvement threshold, followed by a hardware validation that confirms a clearly positive raw-tone reduction in the live chain.

## Validation Trigger
- Run one hardware experiment when software predicts or shows about `3 dB` or more improvement, or when the candidate changes meaningfully enough to justify a live check.
