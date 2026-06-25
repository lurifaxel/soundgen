# Current Goal: One-Command Autonomous Source Recovery

## Objective
Build and run a one-command autonomous source-recovery loop for the current untouched MacBook/JBL Flip 5/LG phone setup.

The command must prepare the testbed, recover fresh phone telemetry, verify raw capture, sweep software-controllable source settings, classify results, retry bounded failures, and write one final machine-readable recommendation or failure report.

The agent should not manually orchestrate prep, polling, individual sweeps, raw-capture checks, or report stitching outside the command.

## Metric
Find at least one source-only condition where:

- target-band tone is at least +6 dB over ambient at the phone
- detected target energy is near the intended frequency
- phone telemetry is fresh during the window
- raw WAV capture succeeds
- no exact 0.0 dB plateau or stale rounded values explain the result
- no clipping or saturation is detected

A condition means:

- frequency
- generated source amplitude
- Mac output volume
- source output device

## Autonomy Requirements
The command must handle, without manual orchestration:

- deterministic phone/Mac prep
- phone heartbeat freshness checks
- mic-meter enable and reset
- raw WAV capture arming and verification
- source frequency/amplitude/volume sweep
- bounded retry after stale telemetry or failed raw capture
- suspicious-result detection, especially exact 0.0
- report generation
- final pass/fail decision

## Search Space
The loop may vary only software-controllable variables:

- frequency
- generated source amplitude
- Mac output volume
- warmup duration
- measurement duration
- retry count
- telemetry reset behavior
- raw-capture retry behavior

The loop must not vary:

- physical phone position
- physical JBL position
- physical JBL hardware volume
- room geometry
- anti-noise amplitude
- controller parameters

## Boundary
Do not run quiet-spot controller search.

Do not optimize cancellation.

Do not test MacBook anti-only authority.

Do not require a human in the room.

Do not treat any controller benchmark as success.

Stop once the command produces either:

- a passing source-only recommendation
- a clear failure report explaining why current geometry is not software-recoverable

## Success Criteria
Produce a single machine-readable source-recovery report containing:

- recommended_frequency_hz
- recommended_source_amplitude
- recommended_mac_output_volume
- source_output_device
- source_over_ambient_db
- target_frequency_error_hz
- telemetry_freshness
- raw_capture_artifacts
- clipping_or_saturation_status
- pass_fail_decision
- reject_reasons
- all tested candidates
- retry history
- prep report path

Success means one command can be run by an agent and returns a trustworthy pass/fail result without hand-orchestrated substeps.

## Abort Criteria
Abort and write a final report if:

- phone heartbeat cannot be made fresh after bounded retries
- raw WAV capture cannot be made reliable after bounded retries
- every tested software-controlled candidate fails source visibility
- all passing-looking candidates depend on exact 0.0, stale telemetry, or repeated rounded values
- clipping or saturation prevents trustworthy measurement
- implementation would require unrelated ANC/controller rewrites

## Validation Path
Add or update focused tests for:

- candidate classification
- suspicious exact 0.0 rejection
- stale telemetry rejection
- raw capture failure handling
- final report schema
- retry decision logic

Then run one bounded hardware sweep through the single command.

The handoff to the next goal is the final report path and, if found, the recommended source-only condition.
