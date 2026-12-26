# Experiment: the window's live views on the practice desk

## Status
- `done`
- Run time: 2026-12-26 about 11:05 to 11:10 UTC. Written after the runs.

## Purpose
Do the live desk view and the two one-minute timelines follow a run?

## Setup
- Simulated only: the `baseline` practice desk on a virtual screen in a cloud container, buttons pressed by a
  script. No sound, phone, camera or Mac.

## Results
- The speaker line showed the test tones, the anti-tones, and silence while cancelling was switched off.
- A practice run has no phone server, so the phone line only follows the run's readings and stops while
  listening. A real run takes the phone's own readings, several a second; that path and the camera picture were
  tried only in unit tests with a made-up reading and a made-up picture.

## Conclusion and next step
Try it on the Mac: the phone line while listening, the camera picture with `--ears`, and whether drawing it
disturbs the sound.
