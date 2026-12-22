# 180 Hz predictive confidence gate relaxation

## Purpose
Let the predictive hold keep updating amplitude unless confidence is clearly poor.

## Hypothesis
The prior 0.5 dB confidence gate was still freezing useful amplitude movement.

## Setup
- Keep the current JBL geometry fixed.
- Use the current 180 Hz predictive wrapper.
- Keep the segmented 5 s hold and the health amplitude floor.

## Procedure
- Lower the predictive hold confidence gate in `scripts/run_phone_predictive_180hz.py`.
- Update the wrapper test to expect the new gate.
- Verify the change with focused tests.

## Success Criteria
- The predictive wrapper uses a less aggressive confidence gate.
- Tests pass.

## Artifacts
- None yet.

## Results
- The predictive hold confidence gate is now `0.25`.

## Conclusion
- The tracker should freeze less often on borderline telemetry.
- That should make amplitude changes more visible during a live hold.

## Next Step
- Re-run replay or one short live 5 second hold if device state is available.
