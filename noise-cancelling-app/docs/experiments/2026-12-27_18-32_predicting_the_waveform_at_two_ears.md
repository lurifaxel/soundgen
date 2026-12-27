# Predicting the waveform at two ears

Simulated only. Follows `2026-12-27_18-00_what_limits_cancelling_a_fridge.md`, where a linear predictor beat the
tone follower at one microphone. Written after the runs.

**Question:** does the gain survive two speakers, two ears, a calibration made with the noise on, delays and errors?

## Method

- Controller (`solve/predict.py`): one filter per speaker on the noise the Mac hears less its own sound, solved for
  the least A-weighted sound at both ears, refitted every 2 s on the last 12 s. A guard mutes when the Mac's
  microphone gets 1.6 times louder than expected; output is clipped at 0.2 of full scale.
- Desk (`simulate_predict_ears.py`): the desk of `simulate_live_ears` with echoes on every path, speakers weak below
  150 Hz, 80 ms round trip, 5 ms blocks. The same calibration code as on the Mac: sweeps at each ear while the noise
  plays, the phone on its own clock (15 ppm, started 1.2 s early).
- "Changed": after calibration the head moves up to 4 cm, the ears' paths arrive 0.15 ms late and a new 5%
  reflection reaches the Mac.
- `python -m noise_cancelling.simulate_predict_ears <recording>`; 30 freesound fridges, 45 s, scored from 15 s,
  mean of both ears.

## What went wrong on the way

| Problem | Effect | Fix |
|---|---|---|
| The Mac hears its speakers about 3 times as loud as the ears do | 2% error in that path ran away | hold back the speakers' sound at the Mac, alike at every pitch |
| Sweeps stopped at 1500 Hz | feedback above it | sweep to 1950 Hz, hold the filters back above 550 Hz |
| Sweep read by plain deconvolution | a loud noise tone spoiled the ear paths, -13 dB | weigh each pitch by how quiet the noise is there |
| Phone clock read from where the sweep peaks | 66 ppm for 15 | compare the two sweeps' whole paths |

## Results

dB(A) quieter at the ears, 30 recordings. The follower figure is the continuous follower's, on its simpler desk.

| | mean | median | at least 1 dB | at least 3 dB | stopped itself | louder at an ear |
|---|---|---|---|---|---|---|
| Follower | 1.56 | | 16 | 4 | | |
| Predictor, as measured | 2.35 | 1.65 | 24 | 6 | 2 | 0 |
| Predictor, changed | 1.90 | 1.48 | 21 | 5 | 2 | 0 |

The two that stopped (209148, 339980) swell more than the guard allows; they gave the follower 0 dB too.

## Limits

One made-up desk; echoes are a few delays, not a room. One noise source, so the ears' noise is fully told by the
Mac's. No speaker distortion, and the microphone and phone noise is small. The Mac stream and the phone recording of
`predict_ears.py` have not run on hardware. The session is rehearsed in `tests/test_predict_ears.py`.

## Decision and next step

Ready for a real try: `python scripts/web_phone.py`, then `python scripts/predict_ears.py`, about 3 minutes, with
the fridge on. Its `c` key measures on against off at an ear.
