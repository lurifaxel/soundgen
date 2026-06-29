# Phone Source Probe Stale Telemetry Fix Plan

## Context
The review found two related problems.

The phone heartbeat could stay fresh while the mic meter was stale.
The source probe also treated tone visibility as a single delta check.

## Findings To Fix
- Heartbeat freshness did not prove live mic buffers were still arriving.
- `is_streaming` could remain true after the mic path stopped updating.
- Source visibility ignored its own confidence and frequency gates.
- The source-probe report did not explain why a candidate was rejected.
- Phone-side signal processing had no direct coverage for freshness and gate logic.

## Implementation Plan
1. Stamp the phone mic status with freshness-aware `ok` and `is_streaming` values.
2. Return explicit telemetry freshness counters from the polling scorer.
3. Require confidence, frequency match, and freshness before marking source visibility true.
4. Surface the new gate values and reject reasons in the GUI report table.
5. Add tests for stale telemetry, low confidence, and wrong-frequency rejection.

## Verification
- Run the focused Python test set after the patch.
- Recheck the source-probe report formatting test.
- Confirm the source probe now fails closed when telemetry stops advancing.
