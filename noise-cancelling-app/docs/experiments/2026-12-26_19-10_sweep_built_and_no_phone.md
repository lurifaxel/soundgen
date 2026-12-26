# Experiment: the single sweep built, and how far no phone at all could get, simulated

## Status
- `done`, simulated only. 2026-12-26.

## Purpose
axel wants the ears followed without the phone. Build the single slow sweep (`18-00` note), and see whether the
phone can be left out altogether.

## The sweep
`live_cancel.py --ears --sweep`: at each ear the phone is held there for 7 readings, then moved about for 28.
`solve/sweep_fit.py` fits the noise and speaker paths as straight lines in space. Where the camera puts the phone
while at the ear counts as the ear, which takes out an error that is the same every time (axel's run showed about
5 cm with the phone at the ear).

`tests/test_live_ears_sweep.py`: made-up room, phone moved at random beside each ear, camera off by 4 cm the same
way every time and 4 mm at random. Aiming with the result gains over 12 dB at both ears at both tones.

## No phone at all
`python -m noise_cancelling.simulate_no_phone`, 100 rooms a row. Median dB over both ears (share of rooms where
the ears got louder). "Assumed": noise at the ears as at the MacBook microphone, speakers as around a ball-shaped
head with no room, scaled by the speaker test.

| Hz | Both assumed | True speakers, noise assumed | True noise, speakers assumed | Measured |
| --- | --- | --- | --- | --- |
| 50 | 0.5 (22%) | 0.6 (23%) | 0.7 (7%) | 0.8 (0%) |
| 100 | 2.6 (25%) | 3.8 (25%) | 4.8 (7%) | 12.7 (0%) |
| 150 | 0.3 (49%) | 2.0 (40%) | 3.5 (23%) | 24.3 (0%) |
| 200 | -3.5 (71%) | -2.1 (68%) | 2.2 (31%) | 35.8 (0%) |

Reusing an earlier measurement without the phone is another matter: `2026-12-24_23-30_reusing_a_calibration.md`
has it within 1.5 dB of a fresh one if the Mac and the noise source are within 1 cm of where they were.

## Decision
`tune`: build nothing that only assumes. Saving a measurement and reusing it is worth building if asked for.

## Next Step
Run `--sweep` on the Mac and compare with the holds.
