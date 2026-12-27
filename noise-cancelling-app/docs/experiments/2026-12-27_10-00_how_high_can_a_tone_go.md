# Experiment: how high can a steady tone usefully be cancelled? (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 09:30 to 10:05 UTC. Written after the runs.

## Purpose
Ear mode handled tones up to about 450 Hz. What are higher tones worth on the recorded hums, how far does a head
movement spoil them, and what helps?

## Method
- The 50 freesound recordings: the hum hunter's rule (steady tones taken down 10 dB, five at most) with its top
  pitch moved from 455 Hz up, median over 8 s windows. A throwaway script.
- `python -m noise_cancelling.simulate_head_distance --frequencies 450 600 750 900 --cases 180` (made-up rooms, one
  measurement at each ear, the head then moved). Its new column "guarded" is the change below.
- Throwaway variants of it (150 rooms): phone 1 or 3 cm off the ear, speakers held back five times more, four
  measuring spots around each ear, aiming at the left ear alone, the anti-tone scaled down as the head moves.

## Results
Recordings the rule calls quieter, by the highest pitch taken:

| Top pitch | "clearly" (3 dB(A)) | "partly" (1 dB) |
| --- | --- | --- |
| 455 Hz | 2 | 8 |
| 720 Hz | 3 | 10 |
| 910 Hz | 5 | 12 |

The big ones are a London power transformer (144559: nearly all of it at 800 and 900 Hz), a 904 Hz mains hum
(721813) and a second transformer take (144550). The 10 dB per tone assumes the head has hardly moved.

Median dB at both ears (share of rooms where it gets louder), one measurement:

| Moved | 450 Hz | 600 Hz | 750 Hz | 900 Hz |
| --- | --- | --- | --- | --- |
| 0 cm | 11.6 (0%) | 10.0 (0%) | 9.7 (1%) | 9.8 (1%) |
| 4 cm | 8.7 (1%) | 6.3 (6%) | 5.1 (8%) | 4.4 (11%) |
| 8 cm | 5.5 (6%) | 2.7 (24%) | 1.7 (34%) | 0.6 (41%) |
| 13 cm | 3.0 (14%) | -0.1 (51%) | -0.6 (61%) | -1.3 (69%) |

Guarded (high tones turned down by how far the camera saw the head move):

| Moved | 600 Hz | 750 Hz | 900 Hz |
| --- | --- | --- | --- |
| 0 to 6 cm | as above | as above | as above, fewer louder at 6 cm (19% for 28%) |
| 8 cm | 2.6 (20%) | 1.9 (24%) | 1.0 (24%) |
| 13 cm | 0.8 (29%) | 0.0 (11%) | 0.0 (1%) |
| 20 cm | 0.0 (0%) | 0.0 (0%) | 0.0 (0%) |

- **Nothing tried widens the reach by more than a centimetre or two.** Phone 1 cm off the ear instead of 3: about
  4 dB more at 0 cm, gone by 4 cm. Speakers held back more: less at rest, little saved. Four spots around the ear:
  about 1 dB more at 4 cm, 2 dB less at rest. Five positions blended: worse at rest from 600 Hz up.
- **Favouring one ear is not worth it.** Aiming at the left alone gives it about 20 dB at rest, but the other ear
  gets 1 to 4 dB, louder in a quarter of rooms, and the left ear loses the advantage within 4 cm.
- Correcting by camera gains nothing at these pitches either.

## Change
`solve/ear_positions.turn_down_high_tones`, used by `live_ears_aim.Pointer`: a tone above 500 Hz keeps its full
anti-tone while head movement times pitch is under 4 cm x kHz (4.4 cm at 900 Hz), loses it evenly up to 10
(11 cm at 900 Hz), and comes back when the head does. The distance is from the nearest measured place, as the
camera sees it. Nothing changes without a camera or at 500 Hz and under. Tests: `tests/test_ear_positions.py`,
the live ear tests and the rehearsal pass.

## Limits
A ball for a head in a made-up room, steady tones, no turning. The camera's depth error on the Mac is not known.
On the recordings ear mode's following also has to keep up:
[following all the time](2026-12-27_10-00_following_drifting_hums_all_the_time.md) gets 144559 to 9 dB on the
made-up desk, today's follower nothing. Only one real reading above 300 Hz exists: 450 Hz, 20 and 11 dB.

## Decision
`keep` the guard. Treat about 900 Hz as usable for a head that stays within a few centimetres, and no higher:
the app looks for tones up to 1000 Hz already.

## Next Step
Try a 600 or 900 Hz tone on the Macs: measure, then lean 3, 6 and 15 cm and check with `c`.
