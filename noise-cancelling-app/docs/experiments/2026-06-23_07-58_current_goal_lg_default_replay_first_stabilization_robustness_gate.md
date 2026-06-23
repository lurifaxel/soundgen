# Current Goal: LG default-source replay-first stabilization robustness gate

## Previous Goal
- The previous active goal was the LG default-source replay-winner gate promotion goal.
- Outcome: `active`
- Status: replay showed a strong narrow rule, but the goal was too confirmation-shaped and needed a broader durability gate.

## Active Goal
1. Build a replay-first stabilization robustness gate for the LG `default` hold path.
2. Use replay to rank the candidate gate across bounded perturbations before any live promotion.
3. Use one LG hardware validation set only after replay confirms the gate is durable enough to matter.

## Current Success Criterion
- Replay produces a small perturbation matrix over raw-window, confidence, stability, and complex-gain settings.
- The promoted gate ranks first or tied first in replay.
- The baseline replay cell stays within `1.0 dB` of `13.127962500872684 dB`.
- A 3-round LG validation then beats canonical by at least `0.5 dB`.
- Candidate final-hold variance is no worse than canonical.

## Abort Criterion
- Replay cannot separate the promoted gate by `0.5 dB`.
- The replay matrix or benchmark fields regress.
- Prep fails twice before hardware validation completes.
- Two validation sets miss gain or variance targets.
