# Practice runs: fixing what would still fail in a live run

Simulated only (`scripts/practice_run.py`), no sound played. Written while the fixes were made.
Follows [the practice version of live runs](2026-12-24_22-50_practice_live_runs.md).

## Findings and fixes

- A stall or a volume change while cancelling ended the run. Now: silence, speaker test again with the Mac's
  microphone, carry the change over to the ears' speaker paths, and continue (PR 82).
- A locked phone failed the hold. Now the run says so, waits up to 3 minutes and repeats the hold, without
  counting it as a failed try (PR 85).
- Phone moving during a hold: with the 0.06 test level a large move gives misfit 0.43 to 0.51 (limit 0.3) and is
  redone. A small slip (misfit about 0.1) passes and costs about 1 dB.
- Fan, three tones: the run stopped in seeds 1 to 5. The tones at 125 and 166 Hz are a quarter as loud at the
  Mac's microphone as 100 Hz and their level wanders (the calibration reported 42%). The estimate from one
  reading was low, so later true readings looked 1.6 times louder, and the guard silenced everything. Now a
  tone under half the loudest one's level is silenced alone when it seems to grow. The loudest tones, the
  volume limit and a single tone behave as before.

## Result

Fan with the real recordings, `python scripts/practice_run.py fan --seed N --references <reference_sounds>`:

| seed | tones left alone | left ear, simulated dB | right ear, simulated dB |
|---|---|---|---|
| 1 | 125, 166 Hz | 7.1 | 5.2 |
| 2 | 125, 166 Hz | -0.5 | 5.3 |
| 3 | 125, 166 Hz | 6.9 | 5.1 |
| 4 | 125 Hz | 6.7 | 6.4 |
| 5 | 125, 166 Hz | -0.2 | 5.3 |

All five run to the end. The run predicted about 13.6 dB for both ears, so the fan still gains much less than
predicted, and in two of five seeds the left ear gains nothing. The anti-tones reach the speaker limit.
