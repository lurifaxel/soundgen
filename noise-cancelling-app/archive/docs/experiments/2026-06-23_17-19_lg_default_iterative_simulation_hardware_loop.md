# Current Goal: LG default iterative simulation-hardware loop

## Objective
Iteratively improve the LG `default` hold controller by using simulation-first candidate search, then hardware verification, then restarting from the best live result until the target is met.

## Metric
Primary metric: five-round mean `baseline_minus_candidate_final_hold_reduction_db`.
Offline gate: a simulation or replay candidate must clear a `3.0 dB` predicted reduction threshold before hardware.
Hardware target: at least `3.0 dB` mean absolute source-only reduction.
Guardrails: candidate mean final-hold reduction must beat canonical by at least `0.5 dB`, and variance must be no worse than canonical.

## Boundary
Run one simulation or replay improvement pass per loop.
Then run one bounded five-round hardware benchmark on the best candidate.
If hardware misses target, feed the result back into simulation and start the next loop.
Stop only if hardware prep fails twice or a bounded loop cannot find a better seed.

## Success criteria
Simulation or replay returns one durable candidate in the hardware-valid threshold band.
The selected candidate is not stale and does not freeze on replay.
The five-round hardware run reaches at least `3.0 dB` mean absolute source-only reduction.
At least `4 / 5` rounds are non-negative versus source-only baseline.
Candidate variance is no worse than canonical.
Candidate beats canonical by at least `0.5 dB` on mean final-hold reduction.
The next loop can start from the new best live result.

## Abort criteria
Replay cannot separate a candidate by at least `0.5 dB`.
The selected replay cell still freezes on stale telemetry.
Hardware prep fails twice.
The five-round hardware run stays below `3.0 dB` mean absolute source-only reduction.
Candidate variance is worse than canonical.
The bounded loop fails to produce a better seed after the offline pass and hardware validation.

## Validation path
Use simulation or replay first for every algorithm change.
Validate the best candidate once on hardware with `JBL Flip 5` and `MacBook Pro Speakers`.
If the live result improves, feed it back into the next simulation pass.
If the live result misses target, restart from simulation instead of repeating the same family.
