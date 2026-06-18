# Current Goal: Quantified LG Default-Source Cancellation Baseline

## Previous Goal
- The previous active goal was the LG PCM capture reliability goal.
- Outcome: `completed`
- Status: LG PCM capture is now repeatable on the LG H870, with `default` as the current baseline source.

## Active Goal
1. Build a repeatable LG `default`-source cancellation baseline.
2. Compare cancellation against a non-cancelled baseline.
3. Report measurable noise reduction with repeatable artifacts.

## Current Success Criterion
- Deterministic prep passes on the LG before every run.
- One command records baseline and cancellation trials using LG `default`.
- Each run stores WAVs, app markers, RMS values, and a concise summary artifact.
- Three clean runs produce non-silent baseline and cancellation WAVs.
- The summary shows repeatable RMS reduction for cancellation versus baseline.

## Abort Criterion
- LG deterministic prep fails and cannot be fixed within the bounded step.
- LG `default` becomes silent in two clean runs.
- App markers do not match the active bundle in two clean runs.
- Baseline and cancellation artifacts cannot be separated reliably.
