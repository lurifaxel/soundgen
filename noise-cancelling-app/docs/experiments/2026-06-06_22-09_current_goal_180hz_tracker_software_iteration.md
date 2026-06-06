# Current Goal: 180 Hz tracker software iteration

## Previous Goal
- The previous active goal was the `5 dB` / `5 s` hold attempt loop on the current `JBL Flip 6` geometry.
- Outcome: `blocked`
- Status: repeated live attempts did not produce a stable hold, and the remaining blocker was external-state instability plus device visibility limits.

## Active Goal
1. Freeze the current best fixed `180 Hz` candidate.
2. Replay the tracker against saved telemetry and raw-audio reports.
3. Make one tracker change at a time to reduce drift, freezing, overshoot, and false confidence.
4. Keep iterating across many software-only changes.
5. Prefer raw-audio stability over telemetry confidence alone.

## Current Success Criterion
- The tracker is measurably more stable on replay than the baseline, with fewer freezes, smaller drift, or less overshoot.

## Validation Trigger
- If a software change looks strong, it can justify one live `5 s` check.
