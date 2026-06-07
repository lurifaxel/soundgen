# 180 Hz predictive hold floor clamp

## Purpose
Keep the predictive hold from shrinking anti-noise below the calibrated health floor after it starts.

## Hypothesis
The live anti-noise still sounded faint because the tracker could relock below the calibrated floor.

## Setup
- Keep the current JBL geometry fixed.
- Use the segmented 5 s predictive hold.
- Use the health-calibrated anti floor from the wrapper.

## Procedure
- Clamp the final hold candidate to the anti floor.
- Pass the anti floor into the hold tracker and relock step.
- Add a regression for the floor clamp.

## Success Criteria
- The relock path cannot reduce anti amplitude below the floor.
- Tests pass.

## Artifacts
- None yet.

## Results
- The relock path now respects the anti floor.

## Conclusion
- The hold cannot quietly decay below the calibration floor.
- That should help keep the anti-noise audible during the live run.

## Next Step
- Replay or run a short live 5 second hold if device state is available.
