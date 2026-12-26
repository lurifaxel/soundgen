# Experiment: live cancelling on tones and recorded hums from a second Mac

## Status
- `done`
- 2026-12-26, 12:11 to 12:24 UTC. axel said yes to sound and left the phone in place; run unattended.

## Purpose
Which noises live mode makes quieter in the real room, by how much, with nobody moving anything.

## Hypothesis
With the phone still, cancelling on will lower each tone at the phone by 10 dB or more against off.

## Control
Phone, Macs and volumes stay put. MacBook speakers cancel at volume 40.

## Variable
The noise: 100, 150 and 200 Hz tones, then the fridge, transformer and freezer recordings.

## Primary Metric
For each tone, median level at the phone with cancelling off minus that with it on.

## Stop Condition
A noise the phone cannot find at the player's volume cap of 60% is skipped.

## Setup
- Noise: the other MacBook's built-in speakers, system volume 44%, player volume 20 rising to at most 60.
- Canceller: this Mac's speakers; phone's browser over Wi-Fi.
- On 25 s, off 8 s, on 15 s, off 8 s. The first 8 s after each switch-on are left out.
- One tone at a time for the sines, up to three for the recordings.

## Run Command
```bash
python3 scripts/noise_player.py --remote                                   # other Mac
python scripts/web_phone.py                                                # this Mac
python scripts/live_series.py --player http://axels-MacBook-Pro-for-Steep.local:8766
```

Code `843e71d`; the last series adds `--hum-tones`. Volumes and hum tones differed between series, below.

## Expected Failure Mode
The two Macs' clocks differ, so the noise drifts against the anti-tone and the quiet does not hold.

## Artifacts
`runs/live/series-20261226-121147`, `-121301`, `-121515`, `-122123`. No raw audio.

## Results
Median dB lower at the phone with cancelling on than off, at the tone's own frequency. One run each.
The other Mac's player was at volume 60 unless said.

| Noise | This Mac's volume | Tones cancelled | dB quieter at the main tone |
| --- | --- | --- | --- |
| 100 Hz, player volume 20 | 40 | 1 | 2.0 (noise about 6 dB fainter than at 60) |
| 100 Hz | 40 | 1 | 13.7 |
| 200 Hz | 40 | 1 | 9.7, speakers at their limit 94% of the time |
| 100 Hz | 55 | 1 | 26.4 |
| 150 Hz | 55 | 1 | 26.6 |
| 200 Hz | 55 | 1 | 29.9 |
| fridge (195 Hz) | 55 | 3 | 2.1 (others -3.5, -4.1) |
| fridge (195 Hz) | 55 | 1 | -1.1 |
| transformer (120 Hz) | 55 | 3 | 12.9 (others -1.1, 2.6) |
| transformer (120 Hz) | 55 | 1 | 19.0 |
| freezer (196 Hz) | 55 | 3 | 16.7 (others -3.8, 0.2) |
| freezer (196 Hz) | 55 | 1 | 16.0 |

Spectrum of the fridge recording: tones at 195.15, 195.41 and 195.56 Hz within 2 dB of each other. They beat
every few seconds, and the controller kept losing the quiet and learning again. The transformer's and
freezer's main tones have nothing within 9 dB beside them.

`hum_check.py --wav` estimates that even with all its tones reduced, each recording as a whole would sound only
1 to 3 dB quieter: the tones are 40 to 55% of it. Not measured here, and nobody has listened.

## Decision
`promote` for steady tones and the transformer and freezer; `tune` for the fridge.

## Conclusion
With the phone still, live mode takes a steady 100 to 200 Hz tone down 26 to 30 dB at the phone across two
Macs, and a real hum's main tone 16 to 19 dB when that tone stands alone. The second and third tones of these
hums gained nothing. Volume 40 is too low for 200 Hz here.

## Next Step
axel listens with the head by the phone, on the transformer and freezer. Then a controller that follows two
close tones, for the fridge.
