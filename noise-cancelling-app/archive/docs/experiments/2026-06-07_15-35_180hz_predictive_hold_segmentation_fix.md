# 180 Hz predictive hold segmentation fix

## Purpose
Let the 5 s predictive hold update anti-noise during the hold instead of only before it.

## Hypothesis
The hold sounded static because the wrapper used one 5 s segment, so the tracker had no mid-hold update point.

## Setup
- Keep the current JBL geometry fixed.
- Use the current predictive 180 Hz wrapper.
- Preserve the existing health calibration and amplitude step changes.

## Procedure
- Set the predictive hold segment default to 1 s.
- Update the wrapper test to expect segmented hold commands.
- Run focused tests.

## Success Criteria
- The predictive wrapper builds a segmented 5 s hold.
- Tests pass.

## Artifacts
- None yet.

## Results
- The predictive hold segment default is now 1 s.

## Conclusion
- The tracker now has multiple opportunities to change amplitude within a 5 s hold.
- That should make live anti-noise changes more audible.

## Next Step
- Re-run replay or a short live 5 s hold when device state is available.
