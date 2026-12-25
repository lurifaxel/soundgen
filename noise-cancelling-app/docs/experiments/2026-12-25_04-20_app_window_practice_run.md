# Experiment: the app window on the practice desk

## Status
- `done`
- Start time: 2026-12-25 04:14 UTC
- End time: 2026-12-25 04:20 UTC
- Written after the runs.

## Purpose
Does the new window (`scripts/app_window.py`) take a run from start to finish: holds at each ear, the
reduction at each ear, off and on, Stop?

## Setup
- Simulated only: the `baseline` practice desk, in a cloud container with a virtual screen. No sound, no phone,
  no Mac. Made-up hum: the reference recordings are not in this container.
- Run options: `--no-camera --max-tones 1 --listen --listen-rounds 0`.
- The window's buttons were pressed by a script.

## Results
- The whole run completed. Holds were asked for left, right, then left, right again for the checks.
- The window showed 21.3 dB at the left ear and 44.1 dB at the right. These are the practice desk's numbers
  and say nothing about real ears.
- Off, on and Finish worked. Stop ended a second run in 0.1 s and said the sound was off.

## Conclusion and next step
The window works against the practice run. Untried on the Mac: how it looks in macOS, the phone setup from
the window, and how fast Stop silences real sound (killed after 5 s at the latest).
