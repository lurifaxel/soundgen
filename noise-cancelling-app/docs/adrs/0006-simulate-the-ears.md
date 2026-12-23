# 0006: Simulate what the ears hear

Status: accepted. Date: 2026-12-23. Extends [0002](0002-phasor-controller.md).

## Context

The goal is less noise for a person, but every result is at the phone's microphone. The
simulator had one listening point and no positions, so it could not say what the ears gain.

## Decision

- `noise_cancelling/room/` models a head (a hard ball with two ears), echoes in a box-shaped
  room, and how loud the MacBook can play at each frequency.
- `noise_cancelling/simulate_ears.py` compares ways of aiming the anti-noise by what they settle
  on, without running a control loop. That is fast enough to try many rooms.
- `simulate.py` keeps testing the control loop. It can now also report places the controller
  does not hear. A test checks that both agree.
- Each case is another room, noise position and slightly different tone, since a single room can
  favour one frequency by luck.

## Consequences

- Ideas for reaching the ears can be compared without hardware.
- Results are good for ranking ideas, not for promising decibels. There is no desk, body or
  furniture, walls absorb every frequency alike, speakers are points, and the head has no outer ears.
- The speaker limit is measured at 100 Hz, guessed below it, and taken as even above 130 Hz.
- Not yet compared with a measurement at a person's ears.
