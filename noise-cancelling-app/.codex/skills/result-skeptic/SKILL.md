---
name: result-skeptic
description: Review test, measurement, and experiment results for suspicious exact values, repeated rounded numbers, stale-looking plateaus, and missing reality checks before accepting conclusions.
---

# Result Skeptic

Use this when reviewing test output, experiment artifacts, hardware measurements, or benchmark summaries.

## Workflow

1. Read the raw result artifact before trusting any summary.
2. Look for suspicious values first:
   - exact `0.0`
   - repeated rounded numbers
   - identical values across windows that should differ
   - flat traces after changing inputs
   - abrupt jumps to a shared plateau
3. Treat those patterns as possible measurement failure, routing failure, stale telemetry, muted output, quantization, or dead logic.
4. Before accepting the result, run at least one direct reality check that is closer to the physical truth than the derived metric.
5. If hardware is involved, verify the device exists, the intended output route is selected, and the signal is plausibly audible or measurable.
6. If a suspicious value survives only in a derived metric, inspect the raw windows, raw samples, and control path.
7. Only accept a clean-looking result after the suspicious-pattern audit and one direct sanity check both agree.

## Repo checks

- Use `./.venv/bin/python src/noise_canceller.py --list-devices` to confirm audio routing targets exist.
- For phone authority work, inspect the per-run `report.json` and `phone_mic_samples.jsonl`.
- Compare ambient, source, and anti windows directly instead of trusting only the headline delta.
- If a speaker result is implausibly exact, verify the speaker path is alive before blaming the algorithm.

## Rules

- Rounded numbers are not proof of precision.
- Exact `0.0` is a warning sign unless the measurement model makes it expected.
- A repeated exact value after input changes should trigger suspicion, not confidence.
- Do not conclude "algorithm failure" before ruling out setup and measurement failure.
- Say explicitly which sanity check was used to clear or confirm the suspicion.

## Example trigger

If several authority runs report exactly `0.0 dB` source-over-ambient after changing frequency or amplitude, pause and verify the speaker path, telemetry path, and raw windows before accepting the result.
