# Experiment: why the long run drifted, the quiet run fell silent and the pass fell short (saved audio)

## Status
- `done`. No sound played or recorded; an analysis of saved files on the Mac.
- Start time: 2026-12-25:13-12 UTC (the analysis was asked for)
- End time: results in by 2026-12-25:13-20 UTC
- This note was written afterwards, from the numbers reported.

## Purpose
Know which fixes are worth making.

## Hypothesis
One of speaker-path error, a changing noise or rough ear readings explains each run.

## Control
The speaker-off windows of the same recording.

## Variable
Session: 104505 (fell silent), 101452 (10 minutes), 110911 (11.3 and 9.9 dB).

## Primary Metric
Speaker size measured over predicted; noise level over time; share of the ear's level left by each cause.

## Stop Condition
Three sessions analysed.

## Setup
Each session's Mac audio in 0.2 s windows, microphone = a x left + b x right + noise, the noise interpolated
from the speaker-off windows.

## Run Command
A throwaway script on the Mac, not kept in the repo.

## Results
- Fell silent: the anti-tones were 25 to 40 times the noise at the Mac. The speakers' size wandered 0.93 to
  1.06 of predicted, an error of 0.4 to 1.6 times the noise, which grows with the anti-tone and so looks like
  a growing noise. Fairly sure.
- 10 minutes: the noise at the Mac itself fell 30% (8.1e-4 at calibration, 5.7e-4 from 134 s, 7.9e-4 at 645 s)
  while the ear's stayed. The calibrated ear/Mac ratio stopped holding. Stalls turned the phase, which the app
  handles. Fairly sure.
- 11.3 and 9.9 dB against a forecast of 20: the ear/Mac ratio moved between hold and check (at least .10 left,
  .20 right of the ear's level, so about 14 dB at most on the right); the Mac's noise 0.6 s ahead was missed
  by 16% (about 16 dB at most); speaker measurement at most .15 to .2 of the Mac noise; ear readings 5 to 8%.
- A speaker path 5 to 15% larger at half level was seen but not established (few readings, mixed with time).

## Decision
- `iterate`

## Conclusion
The main limit is that the noise at the ear is inferred from the Mac's microphone, and the two do not keep a
fixed relation. Refitting it needs a microphone at the ear while cancelling. We see no change to the app alone
that would have saved the 10-minute run or the one that fell silent; the second is warned of since this morning.

## Next Step
Look at predicting the noise better than "as it was", on the recorded hums, and weigh ear microphones.
