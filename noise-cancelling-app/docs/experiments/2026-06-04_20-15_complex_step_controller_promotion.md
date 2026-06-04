# Current Goal: 180 Hz complex-step controller promotion

## Previous Goal
- The previous active goal was the `180 Hz` complex tone-error controller replay loop.
- Outcome: `completed`
- Status: the replay loop and short-window raw-audio scoring are in place, and the replayed control law still failed to converge.

## Active Goal
1. Promote the replay-winning `complex-step normalization` direction into the live `180 Hz` controller path.
2. Keep the fixed recorded replay report as the golden baseline and assert in tests that `complex-step normalization` remains the best variant.
3. Keep the controller configuration explicit in the run report so future edits can compare against the same baseline.

## Current Success Criterion
- The live tracker and replay report both expose the complex-step configuration, and the replay tests pin `complex-step normalization` as the best control-law direction on the fixed `180 Hz` report.

## Status Update
- Outcome: `completed`
- Result: the live tracker now uses complex-step normalization, the replay test pins the best variant, and the full test suite passes.
