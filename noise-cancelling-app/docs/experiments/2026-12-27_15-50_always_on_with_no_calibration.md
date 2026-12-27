# Experiment: what would quieting hums all the time, with no calibration, gain and harm? (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 15:50 to 16:00 UTC. Written after the runs.

## Purpose
axel: people only turn the app on, and it quiets what it can, passively, all the time. With nothing measured at
the ears, how often would a hum get fainter, and how often louder unnoticed?

## Method
`python -m noise_cancelling.simulate_always_on --runs ear-data/*/2026* --recordings recordings/*/*.mp3`
(data from the project files). The app plays, on both speakers, a guess of what the ears need against what
cancels at the MacBook microphone: 5 dB stronger, 40 degrees later (`always_on/profile.py`, a stand-in for the
per-model profiles), times a strength. Following is perfect. What the ears need:

- 34 tones of 90 to 160 Hz at axel's ears from saved runs. The guess was tuned at this desk: flattering.
- 400 made-up rooms per pitch: the same desk and head, another room size and noise place.
- Recordings: 190 home sounds, of which 67 have a steady tone at 90 to 160 Hz standing 6 dB out. Its share of
  the A-weighted sound is changed by the made-up rooms' errors, 100 rooms each.

"Fainter" and "louder" are the tone to both ears together.

## Results

| Ears | Strength | 3 dB fainter | 1 dB louder | 3 dB louder |
| --- | --- | --- | --- | --- |
| axel's desk | 1 | 91% | 3% | 0% |
| axel's desk | 0.5 | 41% | 3% | 0% |
| made-up, 100 Hz | 1 | 48% | 14% | 6% |
| made-up, 100 Hz | 0.5 | 28% | 5% | 2% |
| made-up, 120 Hz | 1 | 30% | 16% | 8% |
| made-up, 120 Hz | 0.5 | 16% | 8% | 3% |
| made-up, 150 Hz | 1 | 20% | 20% | 8% |
| made-up, 150 Hz | 0.5 | 8% | 10% | 3% |

Of all 190 recordings:

| | Tone 3 dB fainter | Tone 3 dB louder | Whole 1 dB(A) quieter | Whole 1 dB(A) louder |
| --- | --- | --- | --- | --- |
| guess, strength 1 | 14% | 3% | 2% | 2% |
| guess, strength 0.5 | 8% | 1% | 1% | 1% |
| calibrated (10 dB off each tone) | 35% | 0% | 6% | 0% |

The same rehearsed through `always_on/decide.py` (`python -m noise_cancelling.always_on.rehearse`): it plays
for a hum, goes silent within a second for music, a call or talk, 10 s after the chair empties, and stays off a
pitch after "worse". This shows the rules work on made-up sound, nothing about a room.

## What makes it safe
- **Strength 0.5.** A wrong guess can then add at most about 3.5 dB where the timing is opposite, and in made-up
  rooms it cuts "louder" to about a third to a half. Full strength only after the listener has said "quieter".
- **Camera head position: does not help** against a wrong guess. The made-up heads all sit in the same place, so
  the whole spread above comes from the room and where the noise is, which a camera does not see. It can say
  that nobody is there.
- **"Worse" key:** catches what the listener notices. A rise of 1 to 3 dB may well pass.
- **Only 90 to 160 Hz.** Above that there is no prediction, so nothing is played.

## A day at home
How many hours a day a person sits by an audible hum is not known, so the gain is per hum, not per hour. It is
small: most home sounds have no tone this can take, and those that do are mostly rush besides. None of the five
spots of [the walk](2026-12-27_16-20_hums_found_around_a_home.md) would have lost 1 dB(A) even calibrated.

## Limits
One desk and listener for the measured ears. The made-up rooms have been harsher than the real one before. The
head does not move. Not wired to any sound: a live version needs the speaker test (or a saved one), the Mac's
"is something playing" and "is the microphone in use" signals, the camera, and the existing runaway stop.
Talk no louder than the background is missed.

One real run since: [at 100 Hz](2026-12-27_17-55_slider_at_100_and_200_hz.md) the guess's timing held at axel's desk.
That is the same desk the guess comes from.

## Decision
`tune`. Do not build a live always-on yet.

## Conclusion
With no calibration, always-on is mostly harmless at half strength and mostly gains nothing outside the desk the
guess came from. One answer from the listener ("quieter?") is what turns a guess into a gain.

## Next Step
When the per-model profiles exist, put them in `always_on/profile.py` and run this again. A real check of the guess
at a second desk or room would say whether the made-up rooms are too harsh.
