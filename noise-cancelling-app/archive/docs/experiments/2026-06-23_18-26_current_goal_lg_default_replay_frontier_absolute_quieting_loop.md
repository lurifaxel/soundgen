# Current Goal: LG default replay frontier absolute quieting loop

## Objective
Broaden the offline replay search over the LG `default` live artifact set.
Include earlier rounds in the search.
Find one durable controller seed that improves absolute source-only quieting over the current replay frontier.
Validate the best seed once on hardware.
Restart from the best live result if it helps.

## Metric
Primary offline metric: the selected replay cell's `raw_capture_rms_reduction_db` must beat the current best replay frontier by at least `1.0 dB`.
The selected cell must not freeze on stale telemetry.
Hardware metric: one bounded five-round benchmark on `JBL Flip 5` and `MacBook Pro Speakers` must achieve at least `3.0 dB` mean absolute source-only reduction.
The candidate mean final-hold reduction must beat canonical by at least `0.5 dB`.
Candidate variance must be no worse than canonical.

## Boundary
Run at most one offline replay sweep over the current and earlier live rounds per loop.
If the sweep produces a better durable candidate, run at most one five-round hardware benchmark.
If hardware misses the target, feed the result back into the next offline sweep.
Stop after two offline sweeps without improvement or two hardware prep failures.

## Success criteria
A replay-selected candidate beats the current replay frontier by at least `1.0 dB` on `raw_capture_rms_reduction_db` and does not freeze on stale telemetry.
The hardware benchmark reaches at least `3.0 dB` mean absolute source-only reduction.
The candidate mean final-hold reduction beats canonical by at least `0.5 dB` and variance is no worse than canonical.
The result is good enough to seed the next loop.

## Abort criteria
No replay candidate improves the current frontier by at least `1.0 dB`.
The selected replay candidate still freezes on stale telemetry or mismatches updates.
Hardware prep fails twice.
The five-round hardware benchmark stays below `3.0 dB` mean absolute source-only reduction.
Candidate variance is worse than canonical.
Two offline sweeps in a row fail to produce a better seed.

## Validation path
Replay first on existing live artifacts and earlier rounds.
Promote only the best durable replay candidate to hardware once.
If hardware improves the live result, feed that result into the next offline sweep.
If hardware misses the target, stop repeating the same family.
Search a broader replay seed.
