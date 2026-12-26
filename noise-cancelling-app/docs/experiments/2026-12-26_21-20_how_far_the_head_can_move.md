# Experiment: how far can the head move from one quick measurement, and is following it worth it?

## Status
- `done`. Simulation, plus a re-reading of today's five-position run. Nothing was played.
- 2026-12-26, about 21:05 to 21:22 UTC.

## Purpose
Ear mode measures each ear once and cancels with a fixed aim. axel felt it worked well even when moving. How far
can the head go at 100 to 300 Hz before that stops helping, and which cheap way of following it goes furthest?

## Method
`python -m noise_cancelling.simulate_head_distance --cases 240` (about 8 min on 4 cores): rooms with echo times
0.25, 0.4 and 0.6 s, phone held 3 cm off each ear, readings 4% off, camera 1.5 cm off, speakers held back as in
live mode (`LIVE_CAUTION`). The head moves in a random direction, a third as much up and down, without turning.
The ways are described at the top of the file. Sensitivity: `--headroom-db 3`, and `--camera-cm 2 --reading 0.1`
(120 cases).

## Results, simulated
Head movement up to which the median room stays at 6 dB or more (in brackets: three rooms in four do), in cm:

| Hz | fixed aim | speakers by camera | phone's walk | sweep | five positions |
| --- | --- | --- | --- | --- | --- |
| 100 | 25 (9) | 27 (10) | over 30 (13) | 27 (14) | over 30 (16) |
| 150 | 25 (12) | 26 (14) | over 30 (17) | 27 (15) | over 30 (19) |
| 200 | 16 (6) | 15 (7) | 22 (8) | 19 (10) | 24 (11) |
| 250 | 13 (3) | 12 (4) | 13 (6) | 16 (6) | 19 (10) |
| 300 | 13 (7) | 12 (6) | 12 (7) | 15 (7) | 19 (10) |

Median dB at 10 and 20 cm:

| Hz | fixed 10 / 20 | walk | sweep | five |
| --- | --- | --- | --- | --- |
| 100 | 10.1 / 6.8 | 11.4 / 8.7 | 11.5 / 7.7 | 11.6 / 8.2 |
| 150 | 11.3 / 7.6 | 12.7 / 9.1 | 12.6 / 8.5 | 13.3 / 10.0 |
| 200 | 8.2 / 4.3 | 9.8 / 6.4 | 9.8 / 5.7 | 10.7 / 7.3 |
| 250 | 7.2 / 3.5 | 7.2 / 4.0 | 7.8 / 4.4 | 8.9 / 5.6 |
| 300 | 7.4 / 3.3 | 7.2 / 2.9 | 8.5 / 4.3 | 9.5 / 5.6 |

- "Louder than nothing" is not reached in the median room within 30 cm. The share of rooms louder at 20 cm with
  the fixed aim: 5% (100 Hz), 8%, 15%, 19%, 20% (300 Hz).
- **Correcting the speaker paths by camera distance gains nothing** (-0.5 to +0.6 dB): the noise changes too.
- **Speakers at their limit** (`--headroom-db 3`): 3 to 6 dB at 10 cm whatever the way. Following gains 1 dB
  or so at most at 20 cm, except 200 Hz (+2).
- Worse camera and readings (2 cm, 10%) move the fixed aim's reach by 3 cm at most.
- Holding the speakers back costs 3 to 5 dB at 0 cm in these rooms and buys no extra reach.

## Results, real (run `runs/live-ears/20261226-185244-113344`, 150 Hz, five positions)
Aim worked out from one held position, scored at each of the other four (20 pairs, camera offsets 6 to 24 cm):

- 6 to 10 cm apart: median 7.5 dB, worst 0.0. 12 to 24 cm: median 9.6 dB, worst 4.7. No pair got louder.
- Distance did not explain the figure. The room was about as kind as the simulated one, or kinder far out.
- Correcting the speaker paths by distance: better in 9 pairs of 20, median 0.5 dB worse. Same verdict.
- These are the phone's spots (3 to 9 cm off the ear), not the ears, one run and one pitch.

## A bug found on the way: five positions are blended with unrelated phases
Each hold's noise and speaker paths carry their own common turn (noise phase at the left ear: 106, 66, 163, 120
and 2 degrees, while path minus noise stays within about 16 degrees). One hold's aim does not mind; blending
holds does (`solve/ear_positions.ears_at`, fed by `live_ears_holds.py`). Predicting one position from the other
four: median 5.2 dB as saved, 9.4 dB with each hold turned by its speaker paths first. Simulated with random
turns, five positions lose 3 to 5 dB at rest and do worse than one measurement near the start; turning them back
recovers 1 to 4 dB of it (at 200 to 300 Hz still 1 dB or so short of the table above). The table above assumes
this is fixed. Sent to "Track ears and phone by camera", which owns the code.

## Limits
The head is a ball, does not turn, and nothing lags. The walk and sweep are given a phone clock that does not
drift. The simulated room has been harsher than the real one about pitch before. The walk was never tried.

## Decision
`discard` correcting by camera distance. No new head following to build now.

## Conclusion
One quick measurement is enough for a desk listener: the median room keeps 6 dB to about 25 cm up to 150 Hz,
16 cm at 200 Hz and 13 cm at 250 to 300 Hz. More measured positions gain about 2 dB at 10 to 20 cm, most from
200 Hz up, and only once the blend is fixed. With the speakers at their limit, a quieter noise or nearer
speakers matter more than following.

## Next Step
Fix the blend's phases. Then, on the Macs at 250 or 300 Hz: measure once, move 15 cm, and check with `c`; build
on the walk or sweep only if that falls under 6 dB.
