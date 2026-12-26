# Listening 2 s for the hum's pitch instead of 3 (from recordings)

No new sound. MacBook microphone recording of a room check, and the three recorded hums.

Pitch of the loudest tone in windows slid over each recording, against the whole recording. Median and 95th
percentile error in Hz; the same tone was found in every window of every length.

| recording | 1 s | 2 s | 3 s | 4 s |
|---|---|---|---|---|
| Mac microphone, 100 Hz | 0.020 / 0.056 | 0.008 / 0.024 | 0.007 / 0.016 | 0.007 / 0.014 |
| freezer buzz, 196 Hz | 0.024 / 0.080 | 0.015 / 0.079 | 0.014 / 0.078 | 0.013 / 0.078 |
| fridge hum, 195 Hz (wanders) | 0.20 / 0.62 | 0.16 / 0.47 | 0.15 / 0.45 | 0.15 / 0.42 |
| transformer, 120 Hz | 0.012 / 0.033 | 0.003 / 0.008 | 0.003 / 0.006 | 0.003 / 0.005 |

## Changed

- `--listen-sec` is 2 s, not 3: about 1 s off every start.
- A saved start reads the noise's level from the silence that ends the speaker test, instead of playing silence
  and waiting again: about 0.8 s off.

Only one of the recordings is from the MacBook microphone. Not tried with sound.
