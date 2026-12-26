# Experiment: reuse the measured ears, and fade instead of stopping, simulated

## Status
- `done`, simulated only. 2026-12-26.

## Purpose
Listening without the phone: measure the ears once and use it in later runs. And axel's head tracking run
(18:53 to 18:58 UTC) lost the anti-tone each time they leaned back 5 to 13 cm.

## Change
`live_ears_saved.py` keeps the measurement in `runs/ears_saved.json`. A later run turns the saved speaker paths by
the speaker test, shifts the places by where the camera sees the head, and offers a check of one ear (`s` skips).
It is measured anew at another pitch (over 1 Hz), when the speakers sound different at the MacBook, or when the
checked ear differs: noise against speakers changed by over 2 times or 1 rad.

Past 3 cm outside the measured places the anti-tones now weaken over 8 cm instead of stopping at once. The sweep
reads its fit up to 12 cm back and asks for the phone to be moved that far.

## Method and result
`tests/test_live_ears_saved.py`, made-up room with another delay in the later run: over 10 dB at both ears with
the check and without; with the noise reaching the ears otherwise, the check refuses and it measures again.

Without the check, a Mac or noise source moved across the desk is not noticed
(`2026-12-24_23-30_reusing_a_calibration.md`: within 1.5 dB of a fresh one at 1 cm, worse further).

## Decision
`tune`

## Next Step
On the Macs: measure, quit, start again and type `c` at the ears.
