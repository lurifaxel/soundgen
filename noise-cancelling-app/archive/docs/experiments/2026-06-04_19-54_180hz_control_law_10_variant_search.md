# Current Goal: 180 Hz control law 10-variant search

## Previous Goal
- The previous active goal was the 180 Hz complex tone-error controller replay pass.
- Outcome: `completed`
- Status: the replay loop is in place, the focused tests pass, and replay showed the current control law still fails to converge on the recorded 180 Hz run.

## Active Goal
1. Run a bounded software-only experiment over the `180 Hz` controller family with exactly 10 passes.
2. Use one fixed recorded replay report and one centered short-window complex tone coefficient metric for every pass.
3. Try the ten named control-law directions, document every replay result, and keep only variants that improve the raw tone metric over baseline.

## Current Success Criterion
- A complete and auditable 10-pass controller search that ranks the variants, identifies the best-performing direction, and shows whether this control-law family can converge or not.

## Status Update
- Outcome: `completed`
- Result: the 10-pass replay search is documented, and `complex-step normalization` is the best-performing variant on the fixed recorded 180 Hz replay report.
