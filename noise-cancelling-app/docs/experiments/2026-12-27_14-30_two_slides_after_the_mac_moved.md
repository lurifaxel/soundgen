# Experiment: a moved Mac or a new pitch without the phone

## Status
- `done`, simulation and saved ear measurements only. 2026-12-27, about 13:50 to 14:15 UTC. Nothing was played.
  Run with throwaway scripts and written up afterwards.

## Purpose
After [the slider](2026-12-27_13-30_slide_instead_of_answering.md), what still sends a user back to the phone is a
moved Mac and a new hum pitch. Can a saved measurement, corrected by what the Mac hears, plus a slide or two, do?

## Method
200 made-up rooms per row. Saved: a phone measurement (5% reading error). Then the Mac (speakers and microphone)
moves, or the pitch changes. The guess is the saved anti-tone, turned by the common change of the speakers at the Mac.
Each slide turns the whole guess: timing (90 degrees either way), then strength (a third to 3 times). The made-up
listener notices 2 dB. "Nothing" is the three slides of the no-phone way.

## Results
Median dB at the worse ear (share of rooms more than 3 dB louder than without).

| 150 Hz | as saved | 1 slide | 2 slides | nothing, 3 slides | fresh phone |
| --- | --- | --- | --- | --- | --- |
| Mac 2 cm | 12.8 (0%) | 12.0 (0%) | 12.5 (0%) | 9.1 (4%) | 14.1 |
| Mac 5 cm | 9.1 (1%) | 10.5 (0%) | 12.5 (0%) | 9.2 (4%) | 13.8 |
| Mac 10 cm | 5.6 (4%) | 7.6 (4%) | 11.8 (1%) | 9.2 (4%) | 13.8 |
| Mac 20 cm | 1.4 (20%) | 4.7 (12%) | 10.0 (4%) | 8.6 (4%) | 13.5 |
| Mac 50 cm | -3.0 (50%) | -0.3 (36%) | 4.1 (13%) | 7.0 (4%) | 12.1 |
| pitch 1 Hz off | 7.7 (5%) | 8.9 (4%) | 12.4 (3%) | 9.4 (4%) | 13.8 |
| pitch 3 Hz off | 1.6 (21%) | 3.8 (16%) | 9.3 (4%) | 8.9 (3%) | 14.2 |
| pitch 10 Hz off | -1.3 (34%) | 0.7 (26%) | 4.2 (10%) | 8.4 (4%) | 13.9 |

| 2 slides against fresh | Mac 5 cm | Mac 20 cm | pitch 3 Hz off |
| --- | --- | --- | --- |
| 100 Hz | 13.7 / 10.8 | 12.0 / 10.1 | 11.5 / 10.9 |
| 300 Hz | 10.2 / 12.2 | 3.2 / 11.8 | 4.4 / 12.6 |

- **One slide is not enough, two come close** (within 2 dB) up to 10 cm at 150 Hz.
- **The app keeps using saved ears after most small moves:** the speaker test refused a 10 cm move in 2% of rooms at
  150 Hz (35% at 300 Hz), 20 cm in 14% (70%). The user then hears less quiet and had only "Measure again".
- **A new pitch does not work** beyond a few hertz. From nothing, three slides are better, and the app already offers
  that where it asks for the phone.

### Do several saved measurements make a first guess that needs nothing? No.
On 40 tones at axel's measured ears (36 runs, 100 to 450 Hz), each scored with what the others say:

| First guess | median dB, worse ear | 6 dB at both | 3 dB louder |
| --- | --- | --- | --- |
| one other run, same pitch | 4.4 | 44% | 19% |
| median of all others, same pitch | 10.8 | 57% | 19% |
| one run 3 to 60 Hz away | 2.0 | 21% | 26% |
| one run further away | -4.6 | 1% | 62% |

## Built
On saved ears and a hum of one tone the quiet screen says "Still hear it? Fine-tune": two slides that start at what is
playing (`user_mode/fine_tune.py`), then "Measure again" as before. The result is written into the saved measurement.
Rehearsed on the fake desk. Not in bed mode.

## Limits
Made-up rooms move the speakers and microphone rigidly, the head stays still, and the listener compares a whole slide
well. Real speaker tests also differ by 0.03 to 0.05 with nothing moved. Not tried with sound.

## Decision
`tune`: try it with sound. Stop looking for a guess that needs nothing for a new pitch.

## Next Step
With a saved measurement, slide the Mac 10 cm, start the app and see whether "Fine-tune" brings the quiet back.
