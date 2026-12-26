# Experiment: live cancel mode from the window, on a made-up desk

## Status
- `done`
- Run time: 2026-12-26 about 11:04 to 11:10 UTC. Written after the runs.

## Purpose
Does the window run `scripts/live_cancel.py`, switch it off and on, stop it, and draw its levels?

## Setup
- Simulated only: the fake desk and phone of `tests/fake_desk.py`, in real time, in a cloud container. No sound,
  phone or Mac. The buttons were pressed by a script.

## Results
- It found the tone, cancelled, switched off and on, and Stop ended it with the report saved.
- The speaker and phone graphs followed: the hum at the made-up phone rose while off and fell while on. The
  fake desk is far cleaner than a room, so its 70 to 90 dB say nothing about real reduction.
- The first run showed no phone line, because readings without a time stamp were ignored. Fixed.

## Conclusion and next step
Try it on the Mac with the phone over Wi-Fi.
