# Current Goal: LG Default Absolute Quieting Lift

## Previous Goal
- The previous active goal was the replay-backed durable hold controller for LG default.
- Outcome: `completed`
- Status: replay and hardware both proved the control path is durable enough to move on to absolute quieting.

## Active Goal
1. Use replay-first selection to find an LG `default` hold controller that improves absolute source-only quieting.
2. Validate one selected controller in a bounded five-round LG hardware run.
3. Keep the candidate no worse than canonical on mean reduction and variance.

## Current Success Criterion
- Replay ranks a durable controller first or tied first.
- The selected controller stays in the hardware-valid threshold band around `min_confidence_db=3` and `min_stability_score=0.25`.
- A five-round LG benchmark beats source-only baseline by at least `3.0 dB` on mean final-hold RMS reduction.
- The candidate also beats canonical by at least `0.5 dB` on mean final-hold reduction.
- Candidate variance is no worse than canonical.
- At least `4 / 5` rounds are non-negative versus source-only baseline.

## Result
- The previous replay-backed controller was validated, but its absolute source-only improvement was too small to count as real quieting.
- The new goal raises the bar to absolute quieting against source-only baseline.

## Abort Criterion
- Replay cannot separate a candidate by at least `0.5 dB`.
- Hardware prep fails twice.
- The five-round validation misses the `3.0 dB` source-only reduction target.
- Candidate variance becomes worse than canonical in the validation set.
