# Current Goal: LG default-source candidate smooth hold

## Previous Goal
- The previous active goal was the LG default-source hold pulse stabilization goal.
- Outcome: `active`
- Status: the baseline harness no longer pulses obviously, but the current best candidate is still not proven smooth and stable.

## Active Goal
1. Prove the current best LG `default` candidate can hold smoothly through the full 10-second final hold.
2. Keep the candidate above the same-session canonical benchmark by at least `0.5 dB`.
3. Keep the candidate's per-round hold variance no worse than canonical.

## Current Success Criterion
- A 3-round candidate benchmark completes against the same-session canonical LG benchmark.
- The report still includes source-only, cancellation, control, confirmation, and final-hold variance fields.
- Candidate final-hold mean is at least `0.5 dB` above canonical.
- Candidate final-hold variance is no worse than canonical.
- All 3 candidate rounds pass the success gate.

## Abort Criterion
- Prep fails twice before one canonical plus candidate set completes.
- Required benchmark fields stop being produced.
- Two completed candidate sets miss either the gain target or the variance target.
- The canonical benchmark or report schema regresses.
