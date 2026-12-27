# Experiment: how short can measuring the ears' area get? (simulated)

## Status
- `done`. Cloud container; nothing was played. 2026-12-27, about 11:35 to 12:15 UTC. Written after the runs.

## Purpose
[25 spots an ear](2026-12-27_11-00_following_the_ears_among_many_spots.md) follow the ears well but take about
4 minutes. How far can that be cut? Target: under a minute for both ears.

## Method
- `python -m noise_cancelling.simulate_spots --spots 25 --cases 48`. New rows "5 guided" and "9 guided": the head
  goes to usual, left, right, forward and back (6 cm, 1 cm off), and for 9 also the corners. Four nearest blended.
- Throwaway scripts (24 rooms): the head moving without stopping at 1.5, 3 and 4 cm/s while the speakers take
  turns every 0.25 s, read as spots or fitted as a sound field over all readings; 3 to 40 places.

## Results
Median dB at both ears (share of rooms louder), head moved 4 and 8 cm from where it usually is. Times are
estimates, not timed: about 6 s to bring the phone to an ear and 4.5 s a place.

| Way | Both ears | 900 Hz, 4 cm | 900 Hz, 8 cm | 600 Hz, 4 cm | 600 Hz, 8 cm |
| --- | --- | --- | --- | --- | --- |
| one measurement with the guard | 10 s | 4.7 (15%) | 1.1 (29%) | 5.7 (4%) | 3.2 (21%) |
| **5 guided places** | about 1 min | 7.7 (0%) | 4.0 (8%) | 9.7 (0%) | 6.1 (6%) |
| 9 guided places | about 1.5 min | 8.9 (0%) | 7.4 (6%) | 10.6 (0%) | 7.5 (2%) |
| 25 random places | about 4 min | 7.1 (6%) | 7.1 (4%) | 7.4 (0%) | 7.4 (2%) |

- **Where the places are matters more than how many.** Nine planned ones match 25 at random.
- **5 keep all of the gain at 4 cm and about half at 8 cm** (900 Hz), in about a quarter of the time.
- **Moving without stopping does not work well.** With about 20 s an ear the best reading gave under 3 dB at 8 cm,
  900 Hz. A turn of the speakers (silent, left, right) takes long enough for the head to move 1 to 3 cm, a large
  part of a 38 cm wave. A field fitted over all readings was good near the start (7 dB at 4 cm after 90 s an ear)
  but not at 8 cm. That throwaway model is harsher on readings than the app's: 4% error on each 0.25 s.
- Starting with one measurement and adding places where the head goes was not built or tried: each new place needs
  the phone back at an ear.

## Change
`--spots` now measures 5 named places ("to the left, and hold"); `--spots 9` adds the corners.

## Limits
Simulated. The places are reached to about 1 cm here; a person told "6 cm" is assumed to stop once the camera sees
4 cm. Times are not measured. The other limits of the 25-spot note hold, mainly the camera's error on the Mac.

## Decision
`keep` 5 as the default of `--spots`.

## Next Step
On the Macs: time `--spots`, then `c` at 4 and 8 cm with a 600 or 900 Hz tone.
