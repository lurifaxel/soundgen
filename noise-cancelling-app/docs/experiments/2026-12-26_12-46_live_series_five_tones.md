# Experiment: the recorded hums again, up to five tones, scoring the whole sound

## Status
- `done`
- 2026-12-26, 12:46 to 12:50 UTC, unattended. The phone had been left since the earlier series; it was still
  sending, and a silent room read the same, but nothing shows that it had not been moved.

## Purpose
Whether several tones (`live.py` after PR 171) make the whole hum quieter at the phone, as replayed
(`2026-12-26_13-00_live_whole_hum_replayed.md`: transformer 3.5, freezer 1.8, fridge -0.5 dB(A)).

## Setup
As `2026-12-26_12-10_live_series_two_macs.md`: this Mac at volume 55, the other Mac's player at 60.
New: a 4 s recording at the phone with cancelling on and one with it off, compared A-weighted.

## Run Command
```bash
python scripts/live_series.py --player http://axels-MacBook-Pro-for-Steep.local:8766 --player-volume 60 \
    --volume 55 --hum-tones 5 --noises fridge-hum-195Hz.wav,transformer-120Hz.wav,freezer-buzz-196Hz.wav
```

## Primary Metric
dB(A) of the recording with cancelling off minus that with it on.

## Results
| Hum | Main tone | Whole sound, dB(A) | 80 to 250 Hz band | Other tones |
| --- | --- | --- | --- | --- |
| fridge | 0.8 | 1.0 | 0 | 0.9, -1.0, -0.3; one left alone for a while |
| transformer | 18.0 | 0.3 | 11 | 0.5, 0.1 |
| freezer | 13.2 | 0.7 | 3 | -1.9, 9.7 (393 Hz), 1.8 |

One run each, one 4 s recording per state. Band figures are from the same recordings.

- A silent recording afterwards read -101 dB(A); the hums read -85 to -91. So the phone's own noise is not
  what limits this.
- In the transformer recordings most of the A-weighted level is above 4 kHz, the same on and off. Low tones
  count for little in dB(A), and the other Mac's speakers probably play them weakly beside the recording's hiss.
  The replay plays the file as it is, which is one likely reason it expected more.

`runs/live/series-20261226-124627`; audio in `runs/web_phone/phone_raw_audio/`.

## Decision
`tune`

## Conclusion
Cancelling takes the transformer's and freezer's main tones down, but through laptop speakers these recordings
are not heard as much quieter.

## Next Step
A listening check by ear. A fairer noise needs a speaker that plays 100 to 200 Hz properly, such as the JBL.
