# Current Goal: Recover a reproducible JBL source-authority condition before any quiet-spot controller search.

## Objective
Recover a reproducible JBL source-authority condition on the current MacBook Pro / JBL Flip 5 / LG phone setup before any quiet-spot controller search.

## Metric
In one bounded loop, find at least one source-only candidate in the target band where:

- phone tone delta is at least +6 dB over ambient
- detected frequency error is within 5 Hz
- telemetry stays fresh during the measurement window
- raw WAV capture exists for the source and ambient windows
- repeat variation across the final confirmation runs is no more than 3 dB
- no exact 0.0 dB plateau or stale rounded value explains the result
- no clipping or saturation is detected

## Boundary
Do not run quiet-spot controller search or optimize cancellation.

Limit the loop to deterministic prep, one narrow source sweep, one raw-capture verification pass, and at most two bounded retries for stale telemetry or late artifacts.

Do not vary physical placement, room geometry, anti-noise settings, or unrelated controller parameters.

Stop once the loop can either recommend one passing source setting or explain that the current geometry is not software-recoverable.

## Success criteria
Produce one machine-readable report containing:

- recommended frequency
- recommended source amplitude
- recommended Mac output volume
- source output device
- source over ambient dB
- frequency error Hz
- telemetry freshness status
- raw capture artifact paths
- repeat variation dB
- pass or fail decision
- reject reasons for failed candidates

## Abort criteria
Abort and report if:

- phone heartbeat cannot be made fresh after bounded retries
- raw WAV capture still does not land reliably
- every tested candidate stays below +6 dB over ambient
- passing-looking candidates depend on stale telemetry, exact 0.0 values, or repeated rounded plateaus
- clipping or saturation prevents trustworthy measurement
- implementation would require unrelated ANC or controller rewrites

## Validation path
Run focused tests for candidate classification, stale telemetry rejection, raw-capture existence, and final report schema.

Then run one bounded hardware sweep through the source-authority command.
