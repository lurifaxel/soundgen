# Experiment: the first cancelling runs at the ears on real hardware

## Status
- `done`
- Start time: 2026-12-24:20-05-11 UTC (run 1), 2026-12-24:20-44-12 UTC (run 2)
- End time:   2026-12-24:20-10-48 UTC (run 1), about 20:48 UTC (run 2)

Written after the runs, which the person started themselves.

Run 1, from the times each prompt was answered:
- listening and speaker test: 34 s
- left ear, with one repeat: 1 min 25 s
- right ear: 55 s
- cancelling: 1 min 12 s
- checks at both ears: about 1 min

## Purpose
Do all the steps work on the MacBook and phone, and how much quieter does a tone get at each ear?

## Hypothesis
None was written down beforehand for the runs. A simulation from that evening's measured speaker paths
had suggested 13 to 26 dB at 600 to 800 Hz, for one tone and a still head.

## Control
The same Mac, phone, person, room, tone and volume in both runs.

## Variable
The distortion test (PR 58) in run 2. It turned out not to run, see Results.

## Primary Metric
How much quieter each ear gets with the anti-tones on than off, in dB.

## Stop Condition
The guided run stops by itself on a runaway, a stall or a step that fails; otherwise the person stops it.

## Setup
- Device(s): MacBook speakers and microphone; Pixel phone on USB as the microphone at each ear. No camera.
- Signal type: an 800 Hz tone from the Mac's own left speaker. This is an easy case: its opposite from
  the same speaker silences it everywhere. It says nothing about a noise in a room.
- Control path: `first_run.py`, following with the Mac microphone.
- Important parameters: up to 5 tones, test amplitude 0.02, 30 s of cancelling before the check.
- Source settings: no JBL speaker. Source amplitude 0.02.
- Anti-noise settings: MacBook speakers, Mac volume 40, anti-tone cap 0.06.
- Commit hash: `7170483` (run 1), `b3f5333` (run 2)
- Hardware check: the setup ended `"ok": true`; the phone answered at both ears.

## Setup Command
```bash
python scripts/prepare_phone_testbed.py --mac-output-volume 40
```

## Run Command
```bash
python scripts/first_run.py --no-camera --debug --mac-tone 800
```

## Procedure
The steps in [the first test](../first-test.md).

## Expected Failure Mode
The ears get no quieter, or the run stops.

## Artifacts
- `runs/sessions/20261224-200511-574266/` (run 1)
- `runs/sessions/20261224-204412-006254/` (run 2)

## Results
Measured, anti-tones on against off:

| Run | Tones found | Left ear | Right ear |
| --- | --- | --- | --- |
| 1 | 800 Hz and a 100 Hz hum | 2.6 dB | 3.0 dB |
| 2 | 800 Hz only | 12.8 dB | 16.7 dB |

Run 1: at 800 Hz alone 2.6 and 3.1 dB; the hum, about 0.00008 at the Mac microphone against 0.0009 for
the tone, 4.0 and 1.8 dB. The left ear hold failed once (the test tones were answered differently
depending on their level) and passed when repeated. No runaway, stall or lost audio. The speaker paths
changed by 13% over the run.

Why so little: the distortion test found "spill" of 39%, 59% and 15% at full, half and quarter level,
and capped the anti-tones at a quarter. The 800 Hz anti-tone needed 0.024 and played 0.0061, which by
itself gives about 2.5 dB. In the saved readings the hum wanders by about its own size with the speakers
silent, and every large spill figure was on the hum. So it was not distortion.

Run 2: only the 800 Hz tone was found, so there was **no distortion test** (it needs two tones) and **the
PR 58 fix was not exercised**. The anti-tones used a third of the cap. The speaker paths changed by 18%
and the ear readings left 11% unexplained. No problem, stall or lost audio.

## Decision
- `tune`: spill must exceed what a tone wanders between silent readings, and a tone under a quarter of
  the loudest is judged against that quarter (PR 58). Tested on run 1's recorded values only.

## Conclusion
Every step runs on the hardware, and an easy tone drops by 13 to 17 dB. A noise in a room is untested.

## Next Step
A noise the Mac does not play, such as a fan with a clear hum.

## Notes
That the changed speaker paths and unexplained readings hold run 2 back is a guess.
