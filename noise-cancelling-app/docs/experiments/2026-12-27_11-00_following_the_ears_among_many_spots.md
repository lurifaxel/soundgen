# Experiment: can tones of 450 to 900 Hz follow the ears, given many measured spots? (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 10:57 to 11:45 UTC. Written after the runs.

## Purpose
axel asked: can't 450 Hz and up work if we follow the ears? One measurement does not
([how high can a tone go](2026-12-27_10-00_how_high_can_a_tone_go.md)). Does measuring many spots once?

## Method
`python -m noise_cancelling.simulate_spots` (made-up rooms, a ball for a head). The phone is held at one ear while
the head moves to random places within 14 cm to each side and to and fro (4 cm up and down) and turns up to 10
degrees; then the other ear. Later the aim comes from the spots nearest to where the camera sees each ear: the
nearest, or four blended. Camera off by 1 cm rms. Scored after a move of 0, 4, 8, 13 cm in a random direction.
Variants of camera error, lag, area (7 cm) and looking up by the middle of the head were throwaway scripts.

## Results
Median dB at both ears (share of rooms louder), area 14 cm, 48 rooms:

| 900 Hz | 0 cm | 4 cm | 8 cm | 13 cm |
| --- | --- | --- | --- | --- |
| one measurement | 14.4 | 4.5 (6%) | -0.2 (54%) | -1.4 (67%) |
| with the high-tone guard | 14.4 | 4.4 (6%) | 1.1 (27%) | 0.0 |
| 100 spots, four blended | 9.0 | 9.7 | 10.3 | 7.1 (6%) |
| 200 spots, nearest | 9.4 | 9.3 | 9.6 | 6.8 (8%) |
| phone swept, head still (200) | 9.8 | 7.7 (6%) | 5.4 (19%) | 1.6 (31%) |

| 600 Hz | 0 cm | 4 cm | 8 cm | 13 cm |
| --- | --- | --- | --- | --- |
| one measurement | 14.6 | 6.9 (4%) | 2.8 (15%) | 0.4 (48%) |
| 100 spots, four blended | 11.4 | 11.1 | 10.3 | 7.7 |

At 450 Hz 100 blended spots give 12.7, 12.4, 11.5 and 10.1 dB, against 12.9, 9.1, 6.0 and 4.0 with one.

- **It clearly helps.** Blending the four nearest beats taking the nearest by 1 to 2 dB.
- **How close the spots must lie:** at 900 Hz, four blended, 0 / 4 / 8 cm moved:

  | Area | 25 spots | 50 spots | 100 spots |
  | --- | --- | --- | --- |
  | 14 cm (nearest spot typically 3.8, 2.9, 2.3 cm away) | 7.3 / 7.6 / 6.2 | 8.6 / 7.7 / 6.7 | 9.6 / 9.5 / 8.5 |
  | 7 cm | 9.8 / 8.8 / 7.4 | 10.7 / 10.4 / 8.0 | 12.1 / 10.4 / 8.9 |

- **Camera error**, 100 spots, 14 cm area, 8 cm move, 900 Hz: 9.7 dB at 0 cm, 8.5 at 1, 6.9 at 2, 5.4 at 3.
- **Lag** (same case, 8.5 dB without): the aim 2 cm behind the head gives 6.5 dB, 6 cm behind 2.7 dB. Ear mode
  re-aims about every 0.6 s, so this holds for a head that has moved and stopped, not one on the move.
- **Head turns:** looking a spot up by the middle of the head, as the app does, instead of by each ear, changes
  little (8.9 against 9.8 at 4 cm, 5.4 against 5.3 at 8 cm; 25 spots, 96 rooms, turns up to 10 degrees).
- The phone swept about a still head cannot stand in above 600 Hz: the head itself has to be where it will be.
- The phase mismatch between measured positions that "Find how far your head can move" reported is fixed
  (`ear_positions._blend` turns each by its paths). Here every spot has a random common phase, and blending works.

## Change
`live_cancel.py --ears --spots` (`live_ears_spots.py`): after the usual pause at each ear, the phone goes back to
each ear for 25 spots; move a little, hold, and it records 2.4 s. About 2 minutes an ear by estimate, not timed.
`ears_at_spots` blends the four nearest; past the spots the high-tone guard still turns tones down. Off without
`--spots`. Spots are not saved between runs.

## Limits
- Simulated, and the app's path only through a fake desk whose head does not move (`tests/test_live_ears_raw.py`).
- Each spot is taken as measured with the head still. Holding a phone at the ear while moving, with the camera
  still seeing the face, is untried, and so is the camera's error on the Mac.
- The noise, the Mac and the room must stay as they were during the spots.

## Decision
`keep` behind the switch.

## Next Step
On the Macs with a 600 or 900 Hz tone: `--spots`, then `c` after moving 4 and 8 cm, against a run without.
