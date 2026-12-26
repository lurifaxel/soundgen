# Experiment: which free recordings of real hums to play as the test noise (analysis only)

## Status
- `done`. Recordings rated on the cloud machine; nothing was played or recorded. Written after the rating.
- Time: 2026-12-26 10:40 to 11:05 UTC

## Purpose
Real fan, fridge and transformer sounds to play on the JBL speaker instead of made-up tones.

## Method
46 recordings (CC0 license filter) from freesound.org, searched for transformer, fridge, freezer, air pump, fan,
buzz and ventilation hum; the site's lossy `hq` mp3 previews. Each made into a loop (`play/loop.py`, the best of
up to three 30 s stretches), then `listen/hum_check.check`, and `simulate_home_hums.cancel` for the dB(A) the
MacBook speakers would take off the loudest tone (90-320 Hz). The scripts that looped over them were throwaway.
For the three picked, `find_tones` on 1.5 s windows, as `live.py` listens.

## Results (simulated)

| Recording | Steady tones, Hz | dB(A) quieter, loudest tone | `hum_check` overall, dB |
| --- | --- | --- | --- |
| [Fridge Humming](https://freesound.org/s/501131/) | 195, 146, 133, 340 | 2.9 | 1.6 to 2.3 |
| [Power transformer in basement](https://freesound.org/s/648726/) | 120, 600 | 2.7 | 1.4 to 2.9 |
| [Fridge Freezer Buzz](https://freesound.org/s/593986/) | 196, 100, 393, 491, 442 | 1.6 | 1.9 to 2.8 |

- All three hold one loudest tone in every 1.5 s window (195.0-195.7, 120.0 and 196.3 Hz), so the live mode can
  lock to it.
- Fans, ventilation and most other fridges rated 1 dB or less.
- Recordings with high `hum_check` upper figures (up to 7 dB) had their tones at 700-1000 Hz, where the low
  figure is 0 and the quick mode's small quiet spot is worst. Not picked.

## Conclusion
A real hum will get only a few dB quieter as a whole (10 dB sounds half as loud). The tone itself should drop
clearly. Laptop-recorded levels and the JBL's own bass will change the figures.

## Next Step
`web_phone.py`, then `live_cancel.py --source-wav runs/hums/fridge-hum-195Hz.wav`, phone by the ear.
