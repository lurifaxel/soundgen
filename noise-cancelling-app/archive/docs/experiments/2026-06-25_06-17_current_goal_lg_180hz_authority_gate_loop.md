# Current Goal: LG 180 Hz authority gate loop

## Objective
Build an authority-gate loop that finds a physically viable tone condition for the current MacBook/JBL/phone setup before any quiet-spot controller search runs.

## Metric
Find at least one condition where source-only tone is +8 to +15 dB over ambient at the phone, Mac anti-only tone is no more than 10 dB below source-only, repeat variation is no more than 3 dB, telemetry and capture are fresh, and no clipping or saturation is detected.

## Boundary
Do not run quiet-spot controller search in this goal.
Do not optimize cancellation in this goal.
Iterate on sweep design, amplitude ranges, frequency ranges, reporting, and measurement reliability until the system can recommend a viable condition or explain why none was found.

## Success criteria
Produce a machine-readable authority report containing recommended_frequency_hz, recommended_source_amplitude, recommended_anti_amplitude, source_over_ambient_db, anti_vs_source_db, repeat_variation_db, pass/fail decision, and reject reasons for failed candidates.
Success means at least one condition passes all metric thresholds.

## Abort criteria
Abort and report back if ambient, source-only, or anti-only windows cannot be measured reliably.
Abort and report back if phone telemetry or capture freshness cannot be trusted.
Abort and report back if all promising candidates fail repeat stability.
Abort and report back if all passing-looking candidates rely on source levels outside the +8 to +15 dB target band.
Abort immediately if implementation would require rewriting unrelated ANC or controller code.

## Validation path
Validate reporting and classification with tests or dry runs.
Run bounded hardware sweeps.
After each pass, choose one: stop with passing recommendation, adjust sweep and continue, or abort with explicit failure reasons.
