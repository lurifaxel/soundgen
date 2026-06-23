# Current Goal: LG default absolute quieting seed search

## Objective
Find an LG `default` hold controller that delivers a real absolute source-only quieting gain, then validate the best candidate on hardware.

## Metric
Primary metric: five-round mean `baseline_minus_candidate_final_hold_reduction_db`.
Target: at least `3.0 dB` predicted offline and at least `2.0 dB` on hardware.
Guardrails: candidate mean final-hold reduction must beat canonical by at least `0.5 dB`, and variance must be no worse than canonical.

## Boundary
Run one offline replay selection pass first.
Allow at most one second offline pass if the first seed is weak.
Then run at most one bounded five-round LG hardware benchmark on the chosen candidate.
Stop and report back if no replay seed clears the offline threshold or hardware prep fails twice.

## Success criteria
Replay returns one durable candidate in the hardware-valid threshold band.
The selected candidate is not stale and does not freeze on replay.
The five-round hardware run reaches at least `2.0 dB` mean absolute source-only reduction.
At least `4 / 5` rounds are non-negative versus source-only baseline.
Candidate variance is no worse than canonical.
Candidate beats canonical by at least `0.5 dB` on mean final-hold reduction.

## Abort criteria
Replay cannot separate a candidate by at least `0.5 dB`.
The selected replay cell still freezes on stale telemetry.
Hardware prep fails twice.
The five-round hardware run stays below `2.0 dB` mean absolute source-only reduction.
Candidate variance is worse than canonical.
The offline search fails to produce a better seed after the bounded replay pass.

## Validation path
Use summary-backed replay to rank candidates first.
Only move to hardware after replay produces a durable seed.
Validate once with `JBL Flip 5` and `MacBook Pro Speakers`.
If the live result misses the target, return to offline search instead of repeating the same family.
