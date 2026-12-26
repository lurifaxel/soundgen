# Experiment: where a start on a saved calibration takes its time

## Status
- `done`, from the code's constants and the fake desk. Nothing played.

## Method
Real starts took 15 to 18 s. Added up the waits on that path; ran `tests/test_user_mode.py` before and after.

## Results
| Step | Seconds |
| --- | --- |
| listening for the hum | 3 |
| pause to sit still | 2 |
| speaker test (13 turns of 0.7 s) | 9 |
| the noise's level at the Mac | 1.2 |
| with more than one tone, the check for distortion | about 5 |

User mode now skips the pause on a saved start, and uses what the microphone heard while the camera started
instead of listening again. Fake desk, two tones, no camera: 21.7 s before, 19.7 s after (the pause). The listening
saves up to 3 s more only where the camera takes that long to start, which the fake desk does not show.

## Limits
Not run on the Mac.

## Decision
`tune`

## Next Step
The speaker test is the largest part. Fewer turns would need the refusal limit (0.05) measured again.
