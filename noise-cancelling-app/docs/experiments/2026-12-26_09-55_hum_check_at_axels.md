# Experiment: listening-only hum check at axel's, looking for a real hum

## Status
- `done`
- Run time: 2026-12-26 about 09:55 UTC. Written afterwards, from the output axel pasted (nothing is saved to disk).

## Purpose
Is there a steady tone in the room worth cancelling as the first real hum over Wi-Fi?

## Setup
`python scripts/hum_check.py` on the Mac. Listens only, plays nothing.

## Results
- One steady tone: 200 Hz, rough estimate 6 to 15 dB quieter. It is about 1% of the sound as ears weigh it.
- With it removed, everything together would be less than 1 dB quieter.
- Tones that come and go or wander, which the app cannot hold: 100 Hz, 147 Hz.

## Conclusion
Not worth a cancelling run: nobody would hear the difference. Much the same pitches as the room hum recorded
earlier (99.9, 147.1, 199.7 Hz, see `2026-12-25_05-40_hum_check.md`), there a larger share of the sound.

## Next Step
Use a made tone or a hum from the JBL speaker, or find a fridge or transformer that `hum_check.py` says yes to.
