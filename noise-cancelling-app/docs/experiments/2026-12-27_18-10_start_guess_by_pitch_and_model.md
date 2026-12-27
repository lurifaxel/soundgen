# Experiment: how good a start can be guessed, by pitch and by Mac

## Status
- `done`, analysis of saved measurements. 2026-12-27, about 15:50 to 16:10 UTC. No new sound was played.

## Purpose
By-ear mode now plays a guessed setting at once and only asks "Is it quieter?". How good is that guess at other
pitches than 150 Hz, and what would it take to know it for another Mac?

## Method
Every saved measurement with both the phone's takes at the two ears and the speaker test (53 readings, one tone in
one run each, 100 to 460 Hz, 2026-12-26 and 27, all the main MacBook Pro at one desk). For each, one anti-tone on
both speakers, set from what cancels at the Mac's microphone times a guess, and the drop at each ear computed from
the measured paths. Mean of the two ears, median over readings.

## Results

| Pitch | Readings | No guess (as at the Mac) | +5 dB, 40 deg (before) | Table by pitch (now) | Both ears quieter, table |
| --- | --- | --- | --- | --- | --- |
| 100 Hz | 8 | 2 dB | 9 dB | 10 dB | 100% |
| 120 Hz | 3 | 4 dB | 9 dB | 7 dB | 100% |
| 150 Hz | 33 | 1 dB | 5 dB | 5 dB | 91% |
| 200 to 250 Hz | 5 | 1 dB | 2 dB | 11 dB | 100% |
| 300 to 460 Hz | 4 | 0 dB | -1 dB | -2 dB | 25% |

The table, [Hz, dB, degrees] against the setting at the Mac: 100: +3, 48. 150: +5, 42. 200: +15, 75. 240: +15, 30.

Real use so far, both at 150 Hz with the slider: from a start of +5 dB and 40 degrees it ended at +4.9 dB, 39 degrees,
and after the Mac was moved at +3.1 dB, 39 degrees.

## How sure
- The table was fitted to the same measurements it is scored on, so its column is hopeful. At 100 and 150 Hz a
  guess fixed before these readings' pitch was looked at (+5, 40) does about as well, which is the firmer part.
- 200 to 250 Hz rests on 5 readings from two sittings that disagree (see the 18:40 note); 120 Hz on one sitting.
- Above 250 Hz the best timing differs from place to place by half a turn: a guess is no good there.
- Each tone of a hum gets its own guess. The by-ear way still plays one tone only, the loudest.
- Head position is not part of the profile: no measurement says where the head was against the camera well enough.

## A profile for another Mac
`solve/start_guess.py` looks the table up by `sysctl -n hw.model`, with the main Mac's table as the general entry. The
model identifier is now in each by-ear run's `report.json`. The main Mac is MacBookPro18,3, which has its own entry, the same as the general one. A profile needs the phone measurement at both ears once
for a hum holding 100, 150 and 200 Hz: `quiet.py --first-time` with such a test tone, about 2 minutes. Two sittings
(the Mac put down anew) would show whether it holds. The other Mac (Mac17,2) can be the second model if its speakers and
microphone work in `quiet.py`, which has not been tried.

## Next Step
Real test: the start guess at 100 and 200 Hz, one run each, a minute each. Each: "Is it quieter?", then if not the
slider, whose end shows how far off the guess was.
