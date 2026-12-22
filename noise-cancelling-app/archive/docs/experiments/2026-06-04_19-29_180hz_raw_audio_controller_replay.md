# Current Goal: 180 Hz raw-audio controller replay

## Previous Goal
- The previous active goal was the bounded 180 Hz hardware validation with raw-audio scoring.
- Outcome: `completed`
- Status: the run was executed and documented, but it showed the predictive hold worsening the raw-audio metric rather than improving it.

## Active Goal
1. Build a short-window raw-audio error extractor for `180 Hz` and prove it on recorded WAVs.
2. Route the predictive hold and replay path through that raw-audio error signal.
3. Tune the raw window and replay parameters on software-only evidence until the failure mode is explicit.

## Current Success Criterion
- A replayed `180 Hz` control path that uses the short-window raw-audio metric, produces distinct control/candidate measurements, and either improves the raw-audio score or clearly demonstrates that the current control law cannot converge without a different update rule.
