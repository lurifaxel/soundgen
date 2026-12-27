# Experiment: which home devices can be cancelled, and would a person hear it? (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 09:35 to 10:30 UTC. Written after the runs.

## Purpose
[50 recordings](2026-12-27_09-30_what_holds_the_recorded_hums_back.md) gave little. Are they like a home, what do
more kinds of device give, and does the verdict match what a person would notice?

## Method
- 142 more recordings from freesound.org (CC0 and CC BY, listed with their results in
  [the csv](2026-12-27_10-30_home_hum_recordings.csv); files in the project's private `recordings/home-hums/`), the
  middle 60 s of each, scored with `python -m noise_cancelling.score_hums`.
- Counted with them: 45 of the earlier 48 (two made with a synthesizer and a hair clipper overlay left out).
  Kind is from each title and description, sorted by hand.
- `python -m noise_cancelling.heard_hums`: tones from 90 to 450 Hz taken down 10 dB (ideal following), then the
  verdict, ISO 532-1 loudness at 35 dB(A), how far a tone stands out, and the same behind a made-up wall.

## Results
`today` is ear mode 1 dB(A) or more; `followed` the five low tones taken out perfectly (1 and 3 dB); `drone` a tone
6 dB or more above the noise around it that would get about 10 dB fainter.

| Kind | Recordings | Today | Followed 1 dB | Followed 3 dB | Drone | Main thing in the way |
| --- | --- | --- | --- | --- | --- | --- |
| Fridge or freezer | 34 | 6 | 22 | 6 | 26 | following loses it (21) |
| Transformer or substation | 17 | 6 | 7 | 4 | 13 | airy, following, tones above 450 Hz (4 each) |
| Charger, lamp, electronics | 23 | 2 | 7 | 2 | 10 | airy (8), following (5) |
| Washer, dishwasher, dryer, dehumidifier, microwave | 36 | 3 | 11 | 2 | 18 | airy (15), following (9) |
| Computer, server, console | 17 | 0 | 4 | 1 | 8 | airy (6) |
| Pump | 27 | 2 | 4 | 1 | 11 | airy (18) |
| Bathroom or kitchen fan, ventilation | 20 | 1 | 4 | 0 | 8 | airy (9), tones above 450 Hz (6) |
| Air conditioner or heat pump | 7 | 0 | 1 | 0 | 2 | airy (4) |
| A room's own hum | 6 | 0 | 0 | 0 | 1 | airy (5) |
| All | 187 | 20 | 60 | 16 | 97 | airy 73, following 50, above 450 Hz 33 |

Today 2 of 187 are 3 dB(A) or more quieter.

**Are the recordings like a home?** Partly. Most are made close to the thing (27 say close or inside; 56 name a
handheld recorder), which keeps the rushing and hiss that a distance or a wall takes away. Behind the made-up wall:

| 187 recordings | As recorded | Behind a wall |
| --- | --- | --- |
| Followed, 1 dB or more | 59 | 125 |
| Followed, 3 dB or more | 17 | 67 |
| Verdict "partly" or better | 40 | 85 |
| Verdict "clearly" | 12 | 43 |

(The two tables' "followed" differ by a recording or two: other excerpts.)

**Does the verdict match hearing?** For the whole sound, mostly: of its 12 "clearly", 11 also lose 20% or more of
their loudness. But of its 147 "no", 58 have a tone that stands 6 dB or more out and would get about 10 dB fainter
(in 21 of them it still stands out a little afterwards). A listener who is bothered by the drone would likely notice.
The one listening test so far agrees: a 100 Hz tone 10 dB down was "slightly nicer"
([2026-12-25_05-45](2026-12-25_05-45_would_the_hum_reduction_be_heard.md)).

**Where to look at home**, best first:
1. A fridge or freezer, a little away from it: the drone is there most often (26 of 34). Today it usually needs
   better following.
2. A mains transformer, lamp ballast or anything else that buzzes evenly: the only kind that already works (6 of 17
   transformers).
3. A hum heard from the next room or through a wall or floor, whatever makes it: the rushing is mostly gone.

Poor first targets: fans, vents, air conditioners, small pumps.

Best new test recordings (today / followed, dB): 268220 lamp 0.0 / 15.5, 124017 computer -0.2 / 6.8, 740110 fridge
1.6 / 6.4, 451164 fridge 4.1 / 5.9, 535945 transformer -0.4 / 5.6, 637546 lamp 0.6 / 5.1.

## Limits
- Gaps: no outdoor heat pump unit and no real neighbour-through-a-wall recording was found; few air conditioners.
- The wall is a mass law with no noise of its own in the room, so it is a best case.
- Loudness assumes 35 dB(A); the true level is unknown, and quiet low tones may be near the hearing threshold.
- The drone figure follows ISO/TS 20065 only roughly, and no person judged these.
- 346629 (a substation, 46 dB) is so clean that it may be synthesized or filtered. Aquarium pumps are many of the
  pumps. Kinds are from descriptions, unchecked by ear.

## Decision
`keep`. The verdict code is the drifting-hum thread's: suggested there that it also says when only the drone goes.

## Next Step
Better following (50 recordings wait on it). At home, try the fridge from the next room, and anything that buzzes.

## Added about 10:45 UTC: the hunter's second line
After a "no", the hum hunter now says "the drone should get fainter; the rest stays" when a steady tone from 90 to
450 Hz stands 6 dB or more out of the noise in its critical band (`hum_check.stands_out_db` on the recording as it
is, no loudness calibration). The main verdict is unchanged. On the 142 new recordings, 112 are mostly "no", and
33 of those get the second line (threshold and measure are simpler than in the table above, so the counts differ).
No person has judged it, and it assumes following that today's ear mode often does not manage.
