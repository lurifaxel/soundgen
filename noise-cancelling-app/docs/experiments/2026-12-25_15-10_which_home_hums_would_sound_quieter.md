# Experiment: which home hums would sound clearly quieter (simulated)

## Status
- `done`. Simulation and analysis of saved recordings; nothing was played or recorded.
- Start time: 2026-12-25:14-50 UTC
- End time: 2026-12-25:15-10 UTC

## Purpose
Pick a noise for the next real run that a listener would notice getting quieter.

## Hypothesis
Only a noise that is mostly steady tone at 90-300 Hz gets clearly quieter.

## Control
The same sound before cancelling.

## Variable
The sound; Mac speakers up close against a pair beside the head; the loudest tone against all tones.

## Primary Metric
A-weighted level; also Zwicker loudness (ISO 532-1) and how far the loudest tone stands out of the noise
around it (after ISO/TS 20065, simplified; below 0 dB it is hardly heard).

## Stop Condition
One pass.

## Setup
Tones taken down by 10 dB (Mac) or 13 dB (pair) up to 160 Hz, 7 or 11 dB above, from
`2026-12-25_14-30_what_to_buy_next_100_to_200_hz`. Public recordings could not be reached from the cloud
machine, and the papers found give their spectra as pictures, so the four home hums are **made up**, shaped
after what the papers say: transformers hum at 100, 200 and 315 Hz
([substation study](https://www.mdpi.com/2076-3417/10/2/637)); a fridge's sound is mostly at 200-750 Hz
([36 dB(A) fridge](https://www.extrica.com/article/25075)). Levels are our choice. The two recordings are the
project's own (`runs/reference_sounds`), scaled to 35 dB(A).

## Run Command
`pip install mosqito; python -m noise_cancelling.simulate_home_hums --wav <mac.wav> <phone.wav> ...`

## Results
All tones taken down. "Stands out" is for the loudest tone, before -> after with the Mac.

| Sound | Mac: dB(A), less loud | Pair: dB(A), less loud | Stands out |
| --- | --- | --- | --- |
| Mains buzz (100, 200, 300 Hz, little else), made up | 7.0, 42% | 9.5, 56% | 65 -> 55 dB |
| Vibrating air pump, made up | 4.2, 27% | 4.8, 33% | 59 -> 49 dB |
| Fridge compressor, made up | 0.9, 12% | 1.0, 13% | 40 -> 30 dB |
| Fan or ventilation, made up | 0.1, 3% | 0.1, 3% | 39 -> 29 dB |
| Room hum of 24 December, at the Mac | 2.3, 14% | 2.4, 15% | 12 -> 2 dB (pair -1) |
| Same, at the phone | 0.1, 6% | 0.1, 7% | 10 -> 0 dB (pair -3) |
| Fan of 24 December, at the Mac | 0.2, 4% | 0.2, 4% | 2 -> -8 dB |

With the loudest tone only, which is what the app does by default, the buzz gets 1.7 dB(A) quieter instead of 7.

With 10 dB off the tones, 3 dB(A) overall needs the tones to be 55% of the A-weighted sound, and 5 dB needs 76%.
`scripts/hum_check.py` prints that share.

## Decision
- `promote`: pick the next noise with `hum_check.py`.

## Conclusion
- A buzz with little rushing gets clearly quieter; fans, ventilation and most fridges do not.
- The 24 December room hum gets little quieter overall, but its tone would about stop standing out.
- For buzzes with overtones, run with `--max-tones 3`.

## Next Step
`hum_check.py` beside each candidate, then `python3 scripts/live_run.py --listen --max-tones 3`.

## Notes
Optimistic for several tones: they share one speaker limit, which this does not model. A recording's share is
a lower bound, since the microphone's own noise counts as sound.
