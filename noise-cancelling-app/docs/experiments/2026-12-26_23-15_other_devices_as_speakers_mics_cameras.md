# Experiment: which other devices would help as speakers, microphones or cameras? (simulated)

## Status
- `done`. Made-up rooms; no sound played. 2026-12-26, about 22:50 to 23:15 UTC.

## Purpose
axel asked to use every speaker, phone, microphone and camera they own. Which of them is worth building?

## Hypothesis
Speakers near the head add the most; a device with a clock of its own only helps if its drift is tracked.

## Method
- `python -m noise_cancelling.simulate_devices --rooms 300`: both ears measured once (4% reading error), aimed as
  live mode aims, worse ear scored, head still or moved. The extra speakers' paths turn by 0, 10 or 30 degrees
  between measuring and cancelling, as a drifting clock would.
- `python -m noise_cancelling.simulate_head_distance --frequencies 300 450 --cases 90 --camera-cm 1.5` and `0.3`,
  for what a second camera (better head position) could add.
- Compared with axel's app run `20261226-223945-189852`: left 20 / 25 / 20, right 22 / 21 / 11 dB at
  150 / 300 / 450 Hz. The simulated Mac alone gets 15 / 12 / 13 dB at the worse ear, so read the differences.

Phones are a guess: 12 cm from each ear, able to reach 0.5 to 2 times the noise there. Not measured.

## Results
Gain at the worse ear over the Mac alone, in dB, at 150 / 300 / 450 Hz.

| Added | Head still | Moved 3 cm | Still, clock off 10° | Still, clock off 30° |
| --- | --- | --- | --- | --- |
| One Bluetooth speaker by the right ear | +2 / +6 / +5 | +2 / +3 / +2 | 0 / +2 / +1 | -4 / -5 / -6 |
| Second MacBook behind and left | +3 / +7 / +9 | +3 / +4 / +3 | 0 / +4 / +3 | -6 / -4 / -5 |
| Both of those | +10 / +11 / +11 | +7 / +6 / +4 | +1 / +4 / +4 | -8 / -5 / -5 |
| A phone by each ear, at half the noise | +6 / +5 / +5 | +4 / +3 / +2 | +5 / +5 / +5 | +2 / +3 / +3 |
| A phone by each ear, as loud as the noise | +8 / +8 / +8 | +6 / +4 / +2 | +5 / +6 / +6 | -1 / +1 / 0 |

- The second MacBook **instead of** the Mac's speakers is worse (-3 dB).
- Moved 8 cm, no setup gains more than 5 dB, and at 450 Hz none more than 2.
- Camera: 0.3 cm of camera error instead of 1.5 cm changes every figure in the head-movement tables by less than
  1 dB. A second or stereo camera would not help.

Not simulated:

- **Two phones as the test microphones**, one at each ear at once: halves the holding, gains no dB.
- **An old phone left beside the head as a test ear:** microphones that stay put lose their gain after a 5 cm move
  ([earlier](2026-12-25_05-05_speakers_or_ear_microphones.md)), and a phone on the shoulder gained about 1 dB.
- **A microphone away from the speakers** to follow the noise, such as a second phone: might stop the dropouts that
  come from the MacBook hearing its own anti-tone ([why 300 Hz cut out](2026-12-26_22-35_why_the_300_hz_anti_tone_cut_out.md)).
- TVs and smart speakers would be AirPlay outputs with about 2 s of delay, and some change their own sound; a watch
  has too small a speaker.

## Decision
`tune`: measure the two unknowns (loudness, clock) before building a third speaker into live mode.

## Conclusion
Extra speakers are worth 5 to 10 dB with the head still and 2 to 7 after a 3 cm move, if each stays within about
10 degrees of its measured angle. At 450 Hz that is 62 µs: 5 ppm of drift reaches it in 12 s, so the drift must be
followed all the time. Quiet phones stand the most drift. How long a Bluetooth speaker or the Pixel holds still,
and whether the Pixel plays 150 to 450 Hz loudly enough, nobody has measured.

## Built
`noise_cancelling/join_check.py`, run by hand only; live mode is unchanged. It reports each tone's loudness at the
MacBook's microphone and how its angle strays, as is, at a constant rate, and following an 18.5 kHz pilot. Tested
on a made-up clock only. The pilot cannot follow a sudden slip; a slip shows as "does not hold".
A third speaker in ear mode itself is not built: calibration, following and the runaway guard all assume two.

## Limits
A ball for a head, made-up rooms, one steady tone at a time, speakers that do not distort. The extra speakers'
paths all turn together.

## Next Step
On the main Mac, quiet room (both about a minute):
1. JBL Flip on a shelf beside the right ear, connected over Bluetooth:
   `python -m noise_cancelling.join_check --speaker "JBL Flip"`.
2. Pixel 12 cm from the MacBook's microphone, a tone generator at 300 Hz, full volume:
   `python -m noise_cancelling.join_check --listen --tone 300`, then 150 and 450.
