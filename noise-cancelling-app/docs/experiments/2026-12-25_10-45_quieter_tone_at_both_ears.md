# Experiment: both ears again with the outside tone much quieter

## Status
- `aborted`. Written afterwards, from the saved results.
- Start time: 2026-12-25:10-45 UTC
- End time: 2026-12-25:10-48 UTC

## Purpose
The run of 10:35 hit the speaker cap. A quieter tone should fit under it.

## Hypothesis
With the tone quieter the anti-tones fit under the cap and both ears get 6 dB.

## Control
The run of 10:35 (session `20261225-103541-145614`).

## Variable
The tone's level. The Mac was to be moved closer too, but was not (speaker-to-ear paths unchanged).

## Primary Metric
dB quieter at each ear.

## Stop Condition
The end of the guided run.

## Setup
As at 10:35, the 400 Hz tone 12 dB quieter at the Mac and 9 to 11 dB quieter at the ears (31 to 44 dB above
the phone's background). Session `20261225-104505-827776`.

## Run Command
`python3 scripts/live_run.py`

## Results
No ear was checked. Forecast 20 dB or more at both ears, 65 to 70% of the cap. Stalls at 10:47:41 and
10:47:55. At 10:48:09 the app fell silent: the noise seemed to grow while cancelling. The Mac's microphone
heard the anti-tones about 20 times louder than the tone, and the speaker measurement was off by up to 9%.

## Decision
- `iterate`

## Conclusion
The cap was solved, and following by the Mac's microphone failed. How much louder than the tone the
anti-tones are at the Mac does not depend on the tone's level (only the cap lowers it): it comes from how
alike the two speakers sound at the ears.

## Next Step
The Mac at half the distance from the head, the tone at the 10:35 level. Predicted from the 10:35 paths:
about 8 dB left and 18 dB right with perfect measurements, anti-tones about 5 times the tone at the Mac.

## Afterwards
- The anti-tones reached .0566 and the Mac heard them at 2.2e-3, against a tone of 1e-4. An earlier reading of
  this as the speaker path depending on the level did not hold up: see the analysis of 13:12 on the same day.
- The app now warns before cancelling when the anti-tones will be over 8 times the noise at the Mac (the 10:35
  run: 3, ran; this run: about 20, fell silent).
- Stalls: the callback missed its deadline (macOS logged "skipping cycle due to overload" for the run's own
  process). Blocks of 2048 samples give it 43 ms instead of 14. Measured silently on the Mac, round trip:
  681 frames .26 s, 1362 .30 s, 2048 .34 s, 4096 .64 s. Not yet shown to stall less, so left out of main: the run
  of 10:57 cancelled well without stalls while measuring, and the change had not been tried in a live run.
