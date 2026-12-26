# Experiment: how well can a hum be foretold, on audio that never repeats?

## Status
- `done` (offline, no sound). Note written as the results came in.
- 2026-12-26, 16:03 to 16:31 UTC; a full run takes about 15 minutes on 4 cores.

## Purpose
If a hum can be foretold, the delay stops mattering. Can anything simple foretell it about 1 s ahead, well
enough to be worth building into live mode (a gain of 2 dB or more)?

## Control and variable
- Control: today's live mode, replayed on the same audio (`simulate_live`, 5 tones).
- Variable: the predictor. "Fitted once" is one linear prediction from the first half; "adapting" refits it
  every 0.25 s on the last 20 s; "long tones" carries on the 20 strongest tones of the last 1 to 3 s.

## Against overfitting
- No loops: the originals (CC0, freesound) and axel's own recordings, never the tiled `sounds/*.wav`.
- Each predictor uses only the past, and is scored on the second half of a recording.
- Settings were picked on nine other freesound recordings (703671, 641208, 144550, 370935, 616829, 717437,
  855983, 573932, 107216), then used unchanged on the recordings below.

## Primary metric
dB(A) quieter on the whole sound, over 90 Hz to 2 kHz; what lies above 2 kHz counts as left in.

## Run command

    python -m noise_cancelling.simulate_prediction --tune <the nine> --report 501131.mp3 593986.mp3 648726.mp3 \
        hum-phone.wav hum-mac.wav fan-phone.wav fan-mac.wav

## Results
The best predictor per cell. 1.2 s is today's live mode, 0.26 s is the sound round trip alone.

| Recording | live replayed | 1.2 s | 0.26 s | 0.05 s |
|---|---|---|---|---|
| fridge (501131) | -1.0 | -0.4 | 2.5 | 6.0 |
| freezer (593986) | 2.1 | 3.0 | 3.5 | 3.6 |
| transformer (648726, 11 s only) | 3.3 | 4.6 | 4.9 | 4.8 |
| axel's hum, phone | 0.7 | 0.5 | 0.5 | 0.5 |
| axel's hum, Mac mic | 2.2 | 1.9 | 1.9 | 1.9 |
| axel's fan, phone | 0.0 | 0.0 | 0.1 | 0.3 |
| axel's fan, Mac mic | 0.1 | 0.1 | 0.3 | 0.4 |

The predictors are ceilings (no speaker, path or head), and the live column has those, so real gains are
smaller than the differences.

## Decision
`discard` for now: nothing built into live mode.

## Conclusion
- At today's 1.2 s no predictor gains 2 dB: at most 0.6 (fridge), 0.9 (freezer), 1.3 (transformer), none on
  axel's hum or fan.
- On the steady hums the delay hardly matters. The fridge is the exception: at 0.26 s it gains 3.5 dB over
  today, which needs anti-noise computed continuously from a streamed microphone, not a better predictor in
  the present 1.2 s cycle.
- axel's recordings stay under 2 dB at every delay: most of their sound above 90 Hz is not foretellable.

## Next step
Score the same predictors on the new few-minute recordings from both Macs with cancelling off.

## Notes
The hum and fan are single recordings from 2026-12-24 and may hold speech or other noise.
