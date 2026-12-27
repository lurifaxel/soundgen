# Experiment: can one Mac's profile serve the other?

## Status
- `planned`. Written 2026-12-27 22:45 UTC, before any sound. Nothing is played until the user confirms the setup.

## Purpose
The start guess (`solve/mac_profiles.json`) was measured on one model, MacBookPro18,3. How differently does a
Mac17,2 sound to itself?

## Method
`python scripts/mac_profile.py` on each Mac, same desk and place: built-in speakers and microphone, Mac volume 40,
about 45 s of sound no louder than an anti-tone may be (0.06 of full scale). Then
`python scripts/mac_profile.py compare <18,3>.json <17,2>.json`. Tried only on a made-up Mac
(`tests/test_mac_measure.py`).

## What it can and cannot tell
- Can: each speaker's level and phase to the Mac's own microphone from 80 to 260 Hz, the delay, how repeatable it is,
  and distortion at the loudest an anti-tone plays.
- Cannot: the path to the ears. The start guess is what the ears need against what cancels at the microphone, so it
  depends on where the microphone and speakers sit in the case. Alike results make a shared profile likely, not sure.
  Unlike results mean the second Mac needs its own, measured with the phone at both ears (about 2 minutes).

## Results, Limits, Decision, Conclusion
Not run yet.

## Next Step
The user confirms the setup, then one run on each Mac.
