# 0007: Aim at the ears, listening with the MacBook microphone

Status: accepted, not yet tried on hardware. Date: 2026-12-23. Extends [0006](0006-simulate-the-ears.md).

## Context

Measuring a steady noise once at each ear is the only way found that reaches both ears. To use it,
some fixed microphone must tell what the noise is doing afterwards. The phone and the Mac run on
separate clocks, so a phase the phone hears drifts away from what the speakers play.

## Decision

- The MacBook's own microphone listens during the calibration and afterwards. It does not move,
  and shares its clock with the speakers.
- The phone is needed only for the calibration: once at each ear, with the speakers silent twice, then
  left and right twice each, then silent. The silent windows give the drift between the clocks.
- `solve/ear_aim.py` turns those readings into what each speaker plays per unit of noise at the
  MacBook microphone. `solve/ear_follow.py` follows the noise from there.
- The follower limits its own commands, so that it subtracts what was really played. Clipping
  them elsewhere made it run away.
- When the noise falls to under 0.3 of its level at the start, the follower stops adjusting the
  pitch, and it never moves the pitch more than 1 Hz from the calibrated one. Without this, a
  noise that paused and came back was left twice as loud as with nothing playing, for good.

## Consequences

- The phone can be put away after calibrating.
- The MacBook microphone hears the speakers louder than the noise, so it must know their paths to
  it well. It learns them at the start, and they change if the lid or anything near it moves.
- The calibration covers one noise position. Several tones are calibrated together, with all
  test tones at once. The simulator takes each tone on its own.
- `ear_session.py` runs this on the Mac, with `play/mac_audio.py` playing and recording on one
  stream. A phone reading and the MacBook reading paired with it can be a fraction of a second
  apart. After the first step the session therefore moves to the noise's own frequency, where
  that delay no longer matters.
