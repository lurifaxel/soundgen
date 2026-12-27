# Experiment: looking for a real hum around a home

## Status
- `done`. 2026-12-27, about 16:10 to 16:18 local time. Nothing was played.

## Purpose
Is there a hum at home worth a first real test, one that is not played by another Mac?

## Method
`scripts/hum_hunter.py`: the user walked around with the phone and saved five spots of 10 s. The recordings stay on
the main Mac in `home-recordings/`, outside git and the backup. Each was scored with `noise_cancelling.score_hums`,
and ear mode was run on the made-up desk with today's following and with continuous.

## Results
Levels are dBFS at the microphone, not sound pressure. "Stands out" is against the pitches around the tone. Gains are
dB(A) off the whole sound at the ears, simulated.

| Rank | Spot | Verdict | All, A-weighted | Main tones (level, stands out) | Today / continuous |
| --- | --- | --- | --- | --- | --- |
| 1 | by a bathroom pump | try | -95 | 100 Hz (-85, 15 dB) | 0.0 / 0.2 |
| 2 | laundry room | try | -104 | 100 Hz (-95, 9 dB) | 0.2 / 0.2 |
| 3 | basement | maybe | -83 | 917, 852, 786, 335, 655 Hz, none stands out | -0.3 / 0.3 |
| 4 | kitchen, second spot | no | -65 | 100 Hz (-74, 4 dB) | 0.0 / 0.0 |
| 5 | kitchen, first spot | try | -65 | 100 Hz (-86, 8 dB), 297 Hz | 0.0 / 0.0 |

- No spot reaches "partly" (1 dB).
- In the basement, cutting everything tone-like perfectly would give 3.9 dB, mostly above what the app reaches.
- 100 Hz, twice the mains frequency, is at four spots. One source or several cannot be told from this.
- Both kitchen recordings very likely hold speech.

## Limits
10 s each. No calibrated level, so how loud any of it sounds is not known. The simulation is a made-up desk.

## Decision
`discard` these spots as the first real test.

## Conclusion
None of the five is a hum the app could make noticeably quieter.

## Next Step
Hunt where a hum is bothering to listen to: close to a fridge, freezer, fan or transformer.
