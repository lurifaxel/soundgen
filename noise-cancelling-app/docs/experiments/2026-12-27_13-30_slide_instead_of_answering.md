# Experiment: less calibration for the user

## Status
- `done`, simulation and saved ear measurements only. 2026-12-27, about 13:05 to 13:55 UTC. Nothing was played.
  The one-hold part was a throwaway script, written up afterwards.

## Purpose
axel: minimize the calibration required by users. Least effort from opening the app to quiet, with as little lost
as possible.

## What a user does today
Seconds are from earlier notes where measured, else estimates. dB is at the ears.

| Case | What the user does | Seconds to quiet | dB |
| --- | --- | --- | --- |
| First start | open, scan, pass the warning, start the microphone, phone to each ear | 64 measured, before the put-down step was dropped; about 45 now (estimate) | 24 and 25 (one run, phone's own reading) |
| Saved start | open | 11 to 13 measured | as fresh: median 25 against 23 at the phone |
| No phone, before | open, press "No phone", about 10 answers | about 80 (estimate) | simulated 6 to 9 at 100 and 150 Hz |
| No phone, now | open, press "No phone", slide and confirm 3 times | about 45 (estimate, 10 s a slide) | simulated 9 at 100 and 150 Hz |
| Bed mode | as above, plus which ear is up; again for the other side | as above | not measured |
| New hum pitch | phone to each ear again | about 30 (estimate, page still open) | as first start |
| Moved Mac | the app says so; phone to each ear again | about 30 (estimate) | as first start |
| `--spots`, high tones | phone at 5 places each ear | about 60 | simulated 4 to 10 after a 4 to 8 cm move |

## Ideas tried
### Slide until quietest, instead of "which was quieter?"
The by-ear way now changes one thing as the slider moves: timing all the way round, then level, then timing finely
(`solve/by_ear_slide.py`). `python -m noise_cancelling.simulate_by_slider <runs>`. The made-up listener stops in the
middle of the places they cannot tell from the quietest. Median worse-ear dB (share with 6 dB at both ears):

| | notices 1 dB: 3 slides | 10 answers | notices 3 dB: 3 slides | 10 answers |
| --- | --- | --- | --- | --- |
| made-up rooms, 100 Hz | 8.6 (65%) | 8.4 (64%) | 8.8 (66%) | 7.1 (55%) |
| made-up rooms, 150 Hz | 9.3 (64%) | 8.8 (65%) | 8.9 (61%) | 6.4 (52%) |
| made-up rooms, 200 Hz | 5.1 (44%) | 5.3 (48%) | 5.3 (45%) | 2.8 (31%) |
| 30 tones at measured ears, 150 Hz | 21.7 (90%) | 14.7 (90%) | 19.4 (90%) | 12.2 (74%) |

The measured-ear figures take the measurement as the truth with a still head, so they are upper bounds for both.

### One hold instead of two, or one hold at a neutral spot: not worth it
Aim from a reading at the left ear only, or at one spot in front of the nose, chin, top or back of the head, in
200 made-up rooms (5% reading error). Median worse-ear dB (share with 6 dB at both):

| Hz | both ears | left ear only | best neutral spot |
| --- | --- | --- | --- |
| 100 | 10.9 (74%) | 7.6 (62%) | 5.8 (49%), top |
| 150 | 14.5 (85%) | 7.8 (58%) | 6.1 (52%), top |
| 200 | 11.6 (81%) | 3.9 (37%) | 2.1 (17%), nose |
| 300 | 11.5 (78%) | 1.4 (24%) | about -0.6 |

On ears measured in real runs, one ear only at 150 Hz gave 2.9 dB at the worse ear (30% with 6 dB, 60 cases,
against 90% or more by slider). It saves about 12 s and costs too much.

### Not tried
- A microphone the user already wears (earbuds, a headset) in place of the phone: no code change would tell us
  whether its noise suppression eats a steady hum. It needs one recording on real earbuds.
- A new hum pitch with nothing done: the noise's way to the ears can only be measured with that noise on.

## Built
The app's "No phone? Do it by ear" now shows a slider and one button, three times, then offers two more slides.
Rehearsed on the fake desk and the made-up room. The screen was looked at on a virtual display, not on a Mac.
`scripts/by_ear.py` still asks yes or no.

## Limits
The made-up listener compares all of a slide perfectly apart from the step they notice. A person's memory of
loudness is worse, and the sound follows the slider with some lag that was not measured. The strength slider was
widened to 10 times either way after the made-up desk needed 40 times the level at the MacBook; axel's ears needed
1.5 to 3.3 times.

## Decision
`tune`: try it with sound.

## Next Step
With a 150 Hz tone from the other Mac: `python scripts/quiet.py --first-time`, choose "No phone? Do it by ear", and
say whether the slider is easy to stop at the quietest place.
