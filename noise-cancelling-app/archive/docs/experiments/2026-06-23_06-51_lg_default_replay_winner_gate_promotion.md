# Current Goal: LG default-source replay-winner gate promotion

## Previous Goal
- The previous active goal was the LG default-source replay-gated stabilization goal.
- Outcome: `active`
- Status: the replay path found a strong narrow rule, but the live tracker still needs a confirmation pass before it can be trusted.

## Active Goal
1. Promote the replay-winning stabilization rule into the live tracker only after replay confirms it still beats the current rule.
2. Keep the best candidate above the same-session canonical benchmark by at least `0.5 dB`.
3. Keep the candidate's per-round hold variance no worse than canonical.

## Current Success Criterion
- Replay ranks the promoted rule first, or tied first, on the latest LG raw artifact.
- Predicted replay improvement stays within `1.0 dB` of `13.127962500872684 dB`.
- A 3-round LG validation then beats canonical by at least `0.5 dB`.
- Candidate final-hold variance is no worse than canonical.
- Required replay and benchmark fields remain present.

## Abort Criterion
- Replay cannot separate the promoted rule from the current live rule by `0.5 dB`.
- Required replay or benchmark fields regress.
- Prep fails twice before validation completes.
- Two validation sets miss gain or variance targets.
