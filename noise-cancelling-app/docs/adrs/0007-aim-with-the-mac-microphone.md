# 0007: Aim at the ears, listening with the MacBook microphone

Status: accepted, [first tried on hardware](../experiments/2026-12-24_20-05_first_cancelling_run.md) 2026-12-24. Date: 2026-12-23. Extends [0006](0006-simulate-the-ears.md).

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
- The follower does not trust the speaker paths it was given. See [below](#when-the-speakers-come-to-sound-different).
- When the noise falls to under 0.3 of its level at the start, the follower stops adjusting the
  pitch, and it never moves the pitch more than 1 Hz from the calibrated one. Without this, a
  noise that paused and came back was left twice as loud as with nothing playing, for good.

## When the phone or the speakers change gain with the level

A phone that levels its microphone while it is held at an ear answers each test tone differently,
and the aim that comes out made the ears 8 to 11 dB louder in an
[independent check](../experiments/2026-12-23_11-15_runaway_fix_check.md). `run_ears.py` now asks for
Android's `voice_recognition` source, on which gain control is meant to be off. Each speaker's second
test tone is also a quarter turn on: a fixed gain answers both alike, a level-dependent one does not,
and from the difference `measure_ear` estimates what share of a level change the gain undoes. Over
0.4, the hold is measured again, and after three such readings the run stops. In simulation with
quiet readings this catches 95% of holds with 70% undone and 79% with 50%, and flags 1% of holds with
a fixed gain. The check found 30% harmless; 4% of those are flagged. With noisier readings or weaker
test tones it catches less, and the existing unsteady-reading check then asks for a new hold
([figures](../experiments/2026-12-23_12-05_phone_gain_control_detection.md)).

## When the speakers distort

A speaker that distorts turns part of a 100 Hz command into 200 Hz, so one tone's anti-tone adds to
another's noise. The quiet test tones do not show it. Before cancelling, the session therefore plays
every anti-tone but one at its full level and measures what that one tone gains. Over a fifth of its
noise, the speaker cap is halved from the loudest anti-tone and it measures again, and after two
halvings the run stops
([figures](../experiments/2026-12-23_13-00_speaker_distortion_check.md)). How much the MacBook
speakers distort is not known. Harmonics that fall between the tones are not looked for, and neither
is distortion that only starts when the noise grows during a run.

## When the speakers come to sound different

The anti-tone is often 2 to 10 times louder than the noise at the MacBook microphone. A change in how
it hears the speakers (3 dB of volume, 8 lost audio samples, a few percent from the lid) then looks
like noise, and the first version answered it with more anti-tone, up to the speakers' limit. With
steady commands one microphone cannot tell a changed path from a changed noise. Changing the commands
on purpose can, so the follower does that:

- **Ripple.** The level goes up and down by up to 5%. The follower corrects its paths from the answer.
- **Dip.** When the noise seems more than about 15% louder or 30% quieter than when last heard without the
  speakers' help, it plays at half strength for one reading to see whether that is true. So a wrong
  path cannot make the anti-tone climb.
- **Silence.** When the noise seems to jump, or a dip does not add up, it falls silent for about 1.2 s,
  listens, and tries at half strength before going on.
- **Lost.** If in two tries in a row the microphone hears the speakers more than about 25% different
  from the calibration, it stays silent for good and says to calibrate again. The session then
  silences every tone.

Silence is never louder than nothing playing, so every doubt ends there. The session is also silent
while it waits for the user, because anti-tones that nobody corrects drift away from the noise.

What remains:

- For one or two readings (0.6 s each) after a sudden change the ears can be louder: up to 6 dB if the speakers'
  phase flips, up to 10 dB if they become 12 dB louder.
- Paths that keep changing fast (half a turn, or 50%, within a minute) can leave the ears up to about 6 dB louder for
  up to about 13 s before it notices. Over ten minutes instead of one, it lasted three readings at most.
- Corrections 0.6 s apart cannot by themselves tell pitches 1.7 Hz apart. The follower therefore also
  reads the last 0.1 s of each window, and takes the pitch from how fast the noise turned within it to
  decide how many whole turns passed between corrections
  ([figures](../experiments/2026-12-23_12-45_sudden_pitch_jump.md)). A pitch more than 1 Hz from the
  calibrated one is still not followed: the ears gain about nothing there. Tones closer than 25 Hz run
  into each other in 0.1 s, so for them this is left out and a jump past 0.8 Hz is still mistaken.
- It only knows what the MacBook microphone hears. If the head or the noise source moves, or the ears were measured
  badly, the ears can get louder and nothing here notices.
- It corrects how the microphone hears the speakers, not the aim. After a change it goes on with (under
  25%), the ears gain less than before.
- Speakers that compress when loud, or sound that takes longer than 0.3 s to come back, make it check over and over
  and mostly stay silent.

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
