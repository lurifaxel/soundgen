# 180 Hz predictive amplitude step gain

## Purpose
Make the live 180 Hz hold adjust anti-noise amplitude more aggressively.

## Hypothesis
The predictive hold was still too timid because its default amplitude step was smaller than the main tracker path.

## Setup
- Keep the current JBL geometry fixed.
- Use the saved 180 Hz artifacts first.
- Leave the health calibration floor in place.

## Procedure
- Raise the predictive hold default amplitude step in `scripts/run_phone_predictive_180hz.py`.
- Update the wrapper test that checks the default.
- Verify the change with focused tests.

## Success Criteria
- The live predictive hold uses a larger amplitude step by default.
- Tests pass.

## Artifacts
- None yet.

## Results
- The predictive wrapper default amplitude step is now `0.004`.

## Conclusion
- The live hold now matches the main quiet-spot tracker default more closely.
- This should make amplitude changes more audible on the next live run.

## Next Step
- Re-run replay or one short live 5 second hold if device state is good.
