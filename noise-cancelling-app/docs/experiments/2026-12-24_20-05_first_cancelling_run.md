# Experiment: the first cancelling run at the ears on real hardware

## Status
- `done`. Date: 2026-12-24, 21:05 to 21:10 (UTC+1). The fix that followed has not been run on hardware.

## Purpose
Do all the steps work on the MacBook and phone, and how much quieter does a tone get at each ear?

## Setup
- MacBook speakers and microphone, phone at each ear, no camera, volume 40.
- The noise was an 800 Hz tone at amplitude 0.02 from the Mac's own left speaker. This is an easy case:
  its opposite from the same speaker silences it everywhere. It says nothing about a noise in a room.
- Code `7170483`. Anti-tone cap 0.06.

## Run Command
```bash
python scripts/prepare_phone_testbed.py --mac-output-volume 40
python scripts/first_run.py --no-camera --debug --mac-tone 800
```

## Results
Measured (`runs/sessions/20261224-200511-574266`):

| | Left ear | Right ear |
| --- | --- | --- |
| All tones, anti-tones on against off | 2.6 dB | 3.0 dB |
| 800 Hz alone | 2.6 dB | 3.1 dB |
| 100 Hz alone | 4.0 dB | 1.8 dB |

- Two tones were found: the 800 Hz tone and a hum at 100 Hz, about 0.00008 at the Mac microphone
  against 0.0009 for the tone.
- The left ear hold failed once (the test tones were answered differently depending on their level) and
  passed when repeated.
- No runaway, no stall, no lost audio. The speaker paths changed by 13% over the run.

Why so little: the distortion test found "spill" of 39%, 59% and 15% at full, half and quarter level,
and capped the anti-tones at a quarter. The 800 Hz anti-tone needed 0.024 and played 0.0061, which by
itself gives about 2.5 dB. In the saved readings the hum wanders by about its own size with the speakers
silent, and every large spill figure was on the hum. So it was not distortion.

## Decision
- `tune`: spill must exceed what a tone wanders between silent readings, and a tone under a quarter of
  the loudest is judged against that quarter (PR 58). Tested on the recorded values, not on hardware.

## Conclusion
Every step runs on the hardware. How much cancelling can reach is still unknown: this run was held back
by the fault above. An earlier simulation from the measured speaker paths suggested 13 to 26 dB at
600 to 800 Hz, for one tone and a still head.

## Next Step
Run the same command again with the fix. Then a noise the Mac does not play, such as a fan.
