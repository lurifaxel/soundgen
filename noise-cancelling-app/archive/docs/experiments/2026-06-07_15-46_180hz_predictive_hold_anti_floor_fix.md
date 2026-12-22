# 180 Hz predictive hold anti-floor fix

## Purpose
Prevent the final hold seed from dropping below the calibrated anti-noise floor.

## Hypothesis
The final hold still sounded faint because the chosen candidate could shrink below the health-calibrated anti amplitude.

## Setup
- Keep the current JBL geometry fixed.
- Keep the segmented 5 s predictive hold.
- Reuse the health calibration floor.

## Procedure
- Add a final-hold anti-floor argument to the quiet-spot runner.
- Pass the calibrated anti floor from the predictive wrapper.
- Update the wrapper test.

## Success Criteria
- The final hold candidate cannot start below the health-calibrated anti floor.
- Tests pass.

## Artifacts
- None yet.

## Results
- The final hold now clamps to the calibrated anti floor.

## Conclusion
- The hold should no longer start quieter than the health diagnostic proved visible.
- That should reduce the chance of a faint live anti-noise start.

## Next Step
- Re-run replay or one short live 5 second hold if device state is available.
