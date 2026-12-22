# Current Goal: 180 Hz complex tone-error controller replay

## Previous Goal
- The previous active goal was the short-window raw-audio controller replay pass.
- Outcome: `completed`
- Status: the centered raw-audio extractor and replay path are in place, but they did not make the controller converge.

## Active Goal
1. Build a software-only replay loop for the `180 Hz` controller that updates from the raw window's complex tone coefficient instead of heartbeat telemetry.
2. Prove in tests that the replayed control path produces a bounded update direction from real recorded WAVs and that the new signal can distinguish control from candidate.
3. Keep the loop tight and repeatable so algorithm changes are validated against one fixed replay report before any new hardware run is considered.

## Current Success Criterion
- A replayed `180 Hz` control path that uses the complex tone coefficient, produces distinct control/candidate measurements, and either improves the raw-audio score in replay or clearly demonstrates that the current control law cannot converge without a different update rule.

## Status Update
- Outcome: `completed`
- Result: the replay loop is in place, the focused tests pass, and replay shows the current control law still fails to converge on the recorded 180 Hz run.
