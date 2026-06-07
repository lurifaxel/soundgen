# 180 Hz predictive complex gain gain

## Purpose
Make the predictive complex-step update move amplitude more strongly.

## Hypothesis
The previous complex-step gain was still too timid for the live hold.

## Setup
- Keep the current JBL geometry fixed.
- Use the saved 180 Hz predictive run.
- Keep the calibrated anti floor, segmentation, and relaxed confidence gate.

## Procedure
- Raise the default complex-step gain in the live tracker and replay harness.
- Update the related tests.
- Replay the saved 180 Hz run.

## Success Criteria
- Replay shows a larger anti-noise amplitude move.
- Tests pass.

## Artifacts
- [Replay report](../../runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/replay/replay_report.json)

## Results
- Replay amplitude moved from `0.000928` to `0.0038890712689875293`.
- Replay phase moved from `201.983` to `216.55078129764257`.
- Tests passed: `62 passed`

## Conclusion
- The stronger gain produces a materially larger correction in replay.
- The live path should now be less timid if telemetry cooperates.

## Next Step
- If device state is available, try one short live 5 second hold.
