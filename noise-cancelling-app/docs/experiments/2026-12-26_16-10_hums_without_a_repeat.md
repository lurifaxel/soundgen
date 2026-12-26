# Experiment: do spliced hums stay as steady as the originals? (offline check)

## Status
- `done`. Run in headless Chromium on the cloud machine; nothing played or recorded. Written afterwards.

## Purpose
The noise player now splices random pieces of a recording (`vary` in `play/noise_player.html`), so that a
predictor cannot learn a loop. The joins must not add bumps of their own.

## Results
Level in 50 ms steps, 0.1th and 99.9th percentile against the median, dB:

| Sound | Spliced, 10 min | Original |
| --- | --- | --- |
| 119.87 Hz tone, 11 s | 0.0 / 0.0 | 0 by construction |
| fridge | -7.5 / +4.9 | -6.4 / +5.0 |
| transformer | -5.0 / +4.4 | -10.1 / +4.8 (its ends included) |
| freezer buzz | -5.2 / +5.0 | -5.3 / +4.9 |

## Conclusion
Joins keep a single tone's phase and level, and leave the recordings about as steady as they were. With several
unrelated tones one join cannot line all of them up, so judge predictors on unlooped originals too.

## Next Step
Tune on some of the recordings and judge on others never tuned on.
