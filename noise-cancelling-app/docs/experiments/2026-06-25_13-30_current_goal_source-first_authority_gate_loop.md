Goal: Source-First Authority Gate For 180 Hz ANC Work

  Objective

  Build a bounded authority-gate loop for the current MacBook/JBL Flip 5/LG phone setup that finds a physically viable
  tone condition before any quiet-spot controller search runs.

  The loop must first recover a trustworthy source-only tone condition. Only after source-only passes should it verify
  MacBook anti-only authority.

  The agent may iterate on frequency, source amplitude, anti amplitude, sweep design, telemetry freshness, raw capture,
  and reporting until it either recommends a passing condition or produces a clear failure report.

  Metric

  Find at least one condition where:

  - source-only tone is +8 to +15 dB over ambient at the phone
  - MacBook anti-only tone is no more than 10 dB below source-only
  - repeat variation is no more than 3 dB
  - telemetry and raw capture are fresh
  - no clipping or saturation is detected

  A condition means:

  - frequency
  - source amplitude
  - anti amplitude

  Source-First Gate

  Before testing anti-only authority, the loop must prove source-only visibility.

  Source-only must show:

  - at least +6 dB over ambient in the target band
  - fresh phone telemetry
  - successful raw WAV capture
  - target-band energy near the intended frequency
  - no exact 0.0 dB plateau or stale rounded values

  If source-only cannot pass this gate, abort anti-only testing and write a clear failure report.

  Boundary

  Do not run quiet-spot controller search in this goal.

  Do not optimize cancellation in this goal.

  The loop may iterate on measurement and sweep design, but it must stop once it can produce either:

  - a recommended passing condition for the next goal
  - a clear failure report with reject reasons

  Success Criteria

  Produce a machine-readable authority report containing:

  - recommended_frequency_hz
  - recommended_source_amplitude
  - recommended_anti_amplitude
  - source_over_ambient_db
  - anti_vs_source_db
  - repeat_variation_db
  - pass_fail_decision
  - reject_reasons
  - telemetry_freshness
  - raw_capture_artifacts
  - clipping_or_saturation_status

  Success means at least one condition passes all metric thresholds.

  Abort Criteria

  Abort and report back if:

  - ambient, source-only, or anti-only windows cannot be measured reliably
  - phone telemetry or capture freshness cannot be trusted
  - source-only cannot reach +6 dB over ambient with fresh raw capture
  - all promising candidates fail repeat stability
  - all passing-looking candidates rely on source levels outside the +8 to +15 dB target band
  - implementation would require rewriting unrelated ANC or controller code

  Validation Path

  Validate reporting and classification with tests or dry runs.

  Run bounded hardware sweeps.

  After each pass, choose one:

  - stop with passing recommendation
  - adjust sweep and continue
  - abort with explicit failure reasons

  The handoff to the next goal is the recommended:

  - frequency
  - source amplitude
  - anti amplitude

  Do not treat any controller benchmark as success for this goal.
