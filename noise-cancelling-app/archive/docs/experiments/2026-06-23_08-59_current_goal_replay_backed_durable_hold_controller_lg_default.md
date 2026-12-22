# Current Goal: Replay-Backed Durable Hold Controller for LG Default

## Previous Goal
- The previous active goal was the LG default-source replay-first stabilization robustness gate.
- Outcome: `completed`
- Status: replay confirmed a live gate, but round-to-round durability still leaves room for a broader controller path.

## Active Goal
1. Build a replay-first controller path that keeps the tuned 180 Hz LG hold stable across small perturbations.
2. Use replay durability scoring before any hardware validation.
3. Validate one selected controller with a bounded five-round LG hardware run.

## Current Success Criterion
- Replay writes a durability matrix over raw-window, threshold, gain, and synthetic telemetry perturbations.
- The selected controller ranks first or tied first by durability score.
- Replay mean improvement stays within `0.25 dB` of the current selected cell.
- Replay p10 improvement beats the current selected cell by at least `0.5 dB`.
- `update_mismatch_count` and `stale_sample_count` do not worsen.
- One five-round LG validation beats canonical mean by at least `0.5 dB`.
- Candidate hardware standard deviation is no worse than canonical.
- At least `4 / 5` hardware rounds are non-negative versus canonical.

## Abort Criterion
- Replay artifacts lack raw audio or telemetry needed for durability scoring.
- No replay candidate beats current p10 by `0.5 dB` while keeping mean within `0.25 dB`.
- Controller changes require breaking existing report fields.
- Hardware prep fails twice.
- The five-round validation misses any hardware success gate.
