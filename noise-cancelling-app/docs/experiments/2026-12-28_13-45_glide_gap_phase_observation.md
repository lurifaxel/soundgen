# Experiment: phase after the speaker-test gap

## Status
- `done`. Started 2026-12-28 13:45 UTC.

## Purpose
Check whether the saved glide could accumulate enough phase error during the controller's update gap to shrink a blended estimate.

## Hypothesis
A held pitch during the speaker test leaves the source phase ahead. Blending old and new phasors can reduce their magnitude.

## Control
Use the steady report's update gap and a steady source.

## Variable
Use the glide report's update gap and the nominal source drift.

## Primary Metric
Phase accumulated during the gap and the magnitude of an equal-weight phasor blend.

## Stop Condition
Calculate once from the saved reports and source. No hardware or playback.

## Setup
Use the last update before the 93 Hz speaker test and the first update after it.
The source start relative to the controller is unknown. Use nominal drift and state the assumed initial pitch error.

## Run Command
`./.venv/bin/python -m scripts.observe_glide_gap`

## Artifacts
`scripts/observe_glide_gap.py` and the saved controller reports.

## Results
- Both reports have 13.653 s between the last update and test completion.
- The glide held 120.118 Hz. The source start offset is unknown.
- At offsets of 6, 9 and 12 s, the source WAV turns 35.2, 84.3 and 133.5 degrees against the held pitch.
- Equal complex blends retain 0.953, 0.741 and 0.395 of the original level.
- Separate amplitude blends retain 1.000 at all three offsets.
- The first resumed glide estimate was 0.00165, versus 0.00249 before the test.

## Decision
`tune`. Test separate amplitude and phase updates against the existing controller.

## Conclusion
The source can turn enough during the gap to shrink a complex average substantially.
The offset, actual correction gain and acoustic subtraction error are unknown.
This calculation cannot establish the cause of the phone's reduced cancellation.
The existing surprise gate can remain unchanged with separate amplitude and phase updates.
The changed estimate can still affect later guard decisions indirectly.

## Next Step
Compare the candidate against the steady control and timing swings.
