# Experiment: live cancelling on tones and recorded hums from a second Mac

## Status
- `planned`: waiting for the phone to be in place and for axel's OK to play sound.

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

## Expected Failure Mode
The two Macs' clocks differ, so the noise drifts against the anti-tone and the quiet does not hold.

## Artifacts
`runs/live/series-<time>/`
