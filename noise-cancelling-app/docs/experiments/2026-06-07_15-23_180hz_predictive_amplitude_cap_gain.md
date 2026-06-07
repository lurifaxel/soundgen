# 180 Hz predictive amplitude cap gain

## Purpose
Check whether the live predictive tracker can move anti-noise amplitude more than a tiny amount during replay.

## Hypothesis
The live amplitude cap is too small, so replay moves are effectively inaudible.

## Setup
- Use the saved `20260606-154817_phone_quiet_spot_search` 180 Hz run.
- Replay the predictive controller offline.
- Raise the live predictive amplitude cap to match the configured amplitude step.

## Procedure
- Update the live complex-step amplitude cap in `scripts/run_phone_quiet_spot_search.py`.
- Update the tracker regression in `tests/test_phone_quiet_spot_search.py`.
- Run focused tests.
- Replay the saved 180 Hz run.

## Success Criteria
- Replay produces a larger anti-noise amplitude move than the previous cap.
- Tests pass.

## Artifacts
- [Replay report](../../runs/phone_predictive_180hz/20260606-154817_phone_quiet_spot_search/replay/replay_report.json)

## Results
- Tests passed: `60 passed`
- Replay amplitude moved from `0.000928` to `0.0033908101459759667`.
- Replay phase moved from `201.983` to `215.89341590663838`.

## Conclusion
- The old cap was too small for a meaningful amplitude move.
- Replay now shows a larger anti-noise adjustment.
- The live path still needs a hardware check before claiming the new step size is sufficient.

## Next Step
- If the device state is good, try one short live 5 s hold.
- Otherwise continue software-only amplitude tuning on saved artifacts.
