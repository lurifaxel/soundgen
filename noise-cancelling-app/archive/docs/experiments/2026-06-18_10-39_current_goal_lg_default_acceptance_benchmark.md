# Current Goal: LG default-source acceptance benchmark

## Previous Goal
- The previous active goal was the LG default-source cancellation baseline.
- Outcome: `completed`
- Status: the canonical LG baseline now produces repeatable positive cancellation reduction on the long hold.

## Active Goal
1. Promote the canonical LG default-source 10-second hold into a repeatable acceptance benchmark.
2. Keep the benchmark bounded and repeatable.
3. Produce an aggregate report that captures the long-hold result cleanly.

## Current Success Criterion
- One bounded command produces repeatable artifacts and an aggregate report.
- The report includes source-only, cancellation, control, confirmation, final-hold variance, and long-hold reduction.
- The benchmark passes when aggregate long-hold reduction stays positive across the configured run set.

## Abort Criterion
- The canonical setup stops producing positive aggregate long-hold reduction.
- Artifacts can no longer distinguish cancellation from source-only and control runs.
- Setup variance prevents repeatable interpretation across consecutive runs.
