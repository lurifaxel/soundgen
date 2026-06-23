# Current Goal: LG Default Absolute Quieting Lift

## Previous Goal
- The previous active goal was the LG default absolute quieting lift.
- Outcome: `ongoing`
- Status: the 3.0 dB bar is too low for a convincing quieting claim.

## Active Goal
1. Use replay-first selection to find an LG `default` hold controller that materially improves absolute source-only quieting.
2. Raise the benchmark to a mean absolute source-only reduction target of at least `4.0 dB`.
3. Keep the selected controller no worse than canonical on mean final-hold reduction and variance.

## Current Success Criterion
- Replay surfaces one durable candidate that does not freeze on stale telemetry in the selected cell.
- The selected controller stays in the hardware-valid threshold band around `min_confidence_db=3` and `min_stability_score=0.25`.
- The replay-selected loose-family seed is `update clipping` from the summary-backed replay path.
- A five-round LG benchmark beats source-only baseline by at least `4.0 dB` on mean final-hold RMS reduction.
- The candidate also beats canonical by at least `0.5 dB` on mean final-hold reduction.
- Candidate variance is no worse than canonical.
- At least `4 / 5` rounds are non-negative versus source-only baseline.
- At least one round reaches `4.5 dB` source-only reduction.

## Result
- The five-round LG validation finished and did not meet the absolute quieting target.
- Candidate mean final-hold reduction was `-7.44 dB`, while canonical was `-0.20 dB`.
- No round was positive versus source-only baseline.
- The strongest saved loose family also failed on current hardware.
- That retest averaged only `0.57 dB` mean final-hold reduction.

## Abort Criterion
- Replay cannot separate a candidate by at least `0.5 dB`.
- The selected replay cell still freezes on stale telemetry after the bounded stale-repeat allowance.
- Hardware prep fails twice.
- The five-round validation misses the `4.0 dB` source-only reduction target.
- Candidate variance becomes worse than canonical in the validation set.
- The best historical loose family still cannot reach a meaningful absolute source-only reduction.

## Boundary
- Run at most one replay-first selection pass before any hardware validation.
- Use hardware only after replay produces a durable candidate or a clear blocker.
- Run at most one bounded five-round LG hardware benchmark per candidate.

## Validation Path
- Reuse the summary-backed replay path to pick the loose-family seed.
- Validate that seed in one five-round LG run when the source device is available.
- If hardware fails the absolute target, treat the seed as not viable and move back to replay selection.
- Do not repeat the same loose family without a new replay-selected improvement.
