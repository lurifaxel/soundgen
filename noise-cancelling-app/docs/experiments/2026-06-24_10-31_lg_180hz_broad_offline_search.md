# Experiment: LG 180 Hz broad offline search

## Status
- `failed`
- Start time: 2026-06-24 10:31 UTC
- End time: 2026-06-24 10:31 UTC

## Purpose
See whether a broader offline search can produce a stronger LG `default` candidate than the current promoted 48-tap profile.

## Hypothesis
Expanding from the quick screen to a full adaptive pass will expose a better validation-quality candidate if the current basin was too narrow.

## Control
The current promoted 48-tap narrowband profile and the latest quick-screen winner.

## Variable
Run `tests/optimize_sim.py --mode full` from the current saved best state.

## Primary Metric
Validation robust score, phone-validation robust score, and whether the winner beats the current promoted profile on validation quality.

## Stop Condition
Stop after one broad offline pass and one result review.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: current persisted best config, full search mode
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: `859676026e5de053d52062f792fac8174385600f`
- Hardware check: not required for this pass

## Setup Command
None.

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode full`

## Procedure
1. Inspect the current saved best config.
2. Run the full optimizer once.
3. Compare the new winner to the current promoted profile.
4. Promote only if the validation-quality comparison is clearly better.

## Expected Failure Mode
The wider search still does not beat the current promoted profile on validation quality.

## Artifacts
- `runs/sim_optimization.json`

## Results
- The full pass returned `filter_len=96`, `step_size=0.03`, `leak=1e-5`, `output_limit=0.7`.
- The candidate passed the offline thresholds, but its validation quality was not strong enough to justify another hardware promotion.
- The search did not produce a hardware-worthy replacement for the current promoted profile.

## Decision
- `discard`

## Conclusion
- The offline basin widened, but it still did not clear the hardware-promotion bar.

## Next Step
Keep searching offline, but change the ranking signal or candidate family before trying hardware again.

