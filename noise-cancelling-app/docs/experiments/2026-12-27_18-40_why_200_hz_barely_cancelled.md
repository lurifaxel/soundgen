# Experiment: why 200 Hz barely cancelled by ear

## Status
- `done`, analysis of saved runs. 2026-12-27, about 16:05 to 16:30 UTC. No new sound was played.

## Purpose
[The 200 Hz slider run](2026-12-27_17-55_slider_at_100_and_200_hz.md) barely cancelled. Was it the speakers' limit,
the start of 5 dB and 40 degrees, or the Mac's microphone being a poor reference there? Would one speaker do better?

## Method
The saved phone measurements at 200 Hz (two runs, 2026-12-26) and 240 Hz (three runs, 2026-12-27), with the speaker
tests. For both speakers, left alone and right alone, the best anti-tone at the two ears, against what cancels at the
Mac's microphone with the same speakers. Then the best single guess for all five.

## Results
| Reading | Right speaker at the Mac, against left | Both: best | Left only | Right only |
| --- | --- | --- | --- | --- |
| 200 Hz a | -10 dB | +15.5 dB, 120 deg | +18.5 dB, 147 deg | +15.0 dB, 27 deg |
| 200 Hz b | -9 dB | +17.5 dB, 75 deg | +22.0 dB, 75 deg | +13.5 dB, 27 deg |
| 240 Hz (3) | -10 to -12 dB | +15 to 16 dB, 12 to 21 deg | +20 to 21 dB, 21 to 24 deg | +6.5 to 9 dB, -18 to -3 deg |

One guess for all five, median drop at the ears: both 13.9 dB, left 13.2, right 11.2. With each, the two 200 Hz
readings get at most 2 dB from the joint guess. Per speaker, both together need the least from each speaker.

The pump's 200 Hz cannot be checked: its run saved no speaker test events.

## Reading
- 40 degrees does not hold at 200 Hz: the phone runs say 75 and 120, and 10 dB more strength than the run started at.
  The run used the old fixed start, not the table (merged later), which has +15 dB and 75 degrees there.
- A start 10 dB too weak cancels at most 3 dB, which alone would explain "barely". The limit may have been in the way
  too; the run saved no history, so that is not known.
- At the Mac's microphone the right speaker is about 10 dB weak at these pitches, so what cancels there says less
  about the ears. One speaker alone, or each with its own strength, does not repair the guess.

## Decision
`tune`: keep both speakers. 200 to 260 Hz is marked "rough" (`how_sure`), and the always-on way stays below 160 Hz.

## Changed beside
The strength slider now ends where the speaker limit is, so none of it is dead, and the screens say when the likely
setting is past the limit. The limit is unchanged. A setting that ended at the limit is not kept for next time.

## Limits
Five readings, fitted to one desk.

## Next Step
200 Hz again with the tone at player volume 20 on the other Mac, then `quiet.py --by-ear` here. Quieter leaves the
speakers room, so it separates the limit from the guess: if "Is it quieter?" is yes, or the slider ends near its
middle, the guess holds; if the slider still says its right end is the speakers' limit, go quieter.
