# Current Goal: LG default-source replay-first stabilization robustness gate

## Previous Goal
- The previous active goal was the LG default-source replay-winner gate promotion goal.
- Outcome: `completed`
- Status: replay-first ranking, live validation, and final gate criteria all converged on a promotable gate.

## Completed Goal
1. Build a replay-first stabilization robustness gate for the LG `default` hold path.
2. Use replay perturbation matrices to rank candidate gates before any live promotion.
3. Use one LG hardware validation set only after replay confirms the gate is durable enough to matter.

## Current Success Criterion
- Replay produces a perturbation matrix over raw-window, confidence, stability, and complex-gain settings.
- The promoted gate ranks first or tied first in replay.
- The baseline replay cell stays within `1.0 dB` of `13.127962500872684 dB`.
- One 3-round LG validation beats canonical by at least `0.5 dB`.
- Candidate final-hold variance is no worse than canonical.

## Result
- Replay produced a 16-cell perturbation matrix and selected `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.5625`.
- A 3-round LG validation with `relock_rounds=1` beat canonical by `0.88 dB` on mean final-hold reduction.
- Candidate final-hold variance was lower than canonical in the validated run.

## Abort Criterion
- Replay cannot separate the promoted gate by `0.5 dB`.
- The replay matrix or benchmark fields regress.
- Prep fails twice before hardware validation completes.
- Two validation sets miss gain or variance targets.
