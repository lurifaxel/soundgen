# Experiment: a third speaker in ear mode, following its clock (made-up desk)

## Status
- `done`. Software only; no sound played. 2026-12-27.

## Purpose
axel asked for more software-only work. Build ear mode's support for one more speaker on a clock of its own, such
as the JBL over Bluetooth, so that it can be tried directly.

## Hypothesis
Two quiet pilot tones from that speaker let the Mac hold its anti-tones to the right angle through drift and skips.

## Method
`python -m pytest tests/test_extra_speaker.py`: live ear mode itself on `tests/extra_desk.py`, a desk made of
samples. The third speaker plays 0.18 s late, at a clock rate set by the case. Tones at 150 and 300 Hz.

## Results
| Case | What happened |
| --- | --- |
| Clock 3, 20 or -150 ppm off | followed, rate read within 1 ppm, both ears more than 15 dB quieter at 45 s |
| 20 ppm, with the following switched off | spoiled or dropped: the test can tell |
| One skip of 0.02, 0.8 or -2.1 ms | made up for, more than 15 dB at both ears |
| Five skips in 12 s | dropped ("keeps jumping"), the Mac's two go on, more than 10 dB |
| Speaker moved (its sound turned half round) | dropped by the proof, more than 10 dB |
| Pilot not heard at the start | left out, ears measured with two speakers |
| Check (`c`) and aim again (`a`) | work with three |

These dB show that the logic holds, not what a real desk gives. What three speakers are worth was
[simulated earlier](2026-12-26_23-15_other_devices_as_speakers_mics_cameras.md).

## Built
`python3 scripts/live_cancel.py --ears --extra-speaker "JBL Flip"`. Off unless named.

- Pilots at 18.5 and 18.7 kHz. The second tells whole periods of the first apart (54 µs), so a skip is measured
  and not only noticed.
- The extra speaker's tones are turned by what its clock moved. The calibration and followers see three speakers.
- About every 30 s it is switched off for a moment: the MacBook must lose what was measured of it, within about
  20 degrees, or after two misses it is dropped. Where it adds under 5% of what the MacBook hears, this says nothing.
- With it, the ears are measured by long holds, not the quick pause, and nothing is saved or reused. The sweep is
  off. The guided run and the user app are unchanged.

## Limits
Not tried with sound. A Bluetooth codec may cut 18.5 kHz: then it is left out and the run says so. A speaker more
than about 0.3 s late would spoil the speaker test. The made-up pilots are far above the made-up microphone noise.
The speaker's own knob is not covered by the Mac's volume limit: the app's cap per tone is the same as for the Mac,
so set the knob at about half.

## Decision
`tune`: needs the real speaker.

## Next Step
On the main Mac: `join_check --speaker "JBL Flip"` (is the pilot heard, does the clock hold), then the command
above, holding the phone at each ear when asked, and `c`.
