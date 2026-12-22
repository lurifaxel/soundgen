# Current Goal: LG default-source variance gate

## Previous Goal
- The previous active goal was the quantified LG default-source cancellation baseline.
- Outcome: `active`
- Status: cancellation can produce positive confirmation windows, but the result is not repeatable enough yet.

## Active Goal
1. Establish a repeatable LG `default`-source interleaved quiet-spot baseline.
2. Quantify run-to-run variance across confirmation and hold windows.
3. Prove or bound measurable cancellation against the source-only baseline.

## Current Success Criterion
- Deterministic prep passes on the LG before every run.
- One command records source-only, cancellation, and control artifacts.
- Three clean runs stay non-silent and keep the artifacts separable.
- The summary reports confirmation reduction, hold behavior, and variance across repeats.
- The result either shows repeatable positive reduction or clearly isolates the variance blocker.

## Abort Criterion
- LG deterministic prep fails and cannot be fixed within the bounded step.
- LG `default` becomes silent in two clean runs.
- App markers mismatch twice.
- Baseline and cancellation artifacts still cannot be separated after three clean runs.
- Variance remains too high to trust the cancellation baseline.
