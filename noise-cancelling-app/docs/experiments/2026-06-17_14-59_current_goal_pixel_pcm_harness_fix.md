# Current Goal: Pixel PCM harness fix

## Previous Goal
- The previous active goal was the Pixel 10 PCM mic probe.
- Outcome: `blocked`
- Status: Pixel setup passed, but captures returned zero samples or silence.

## Active Goal
1. Fix the native PCM lifecycle or bundle reload path.
2. Stop repeated native start and stop cycles.
3. Rerun the five-source PCM mic smoke.
4. Compare Pixel 10 against the LG H870 baseline only after usable audio exists.

## Current Success Criterion
- The Pixel uploads non-silent WAVs for at least one PCM source.
- The five-source result is recorded with the exact app and commit used.
- The patched hook must actually be observed on device.
