# Experiment: the first live always-on, rehearsed on a made-up Mac (simulated)

## Status
- `done`. Cloud container; nothing played or recorded. 2026-12-27, about 16:45 UTC.

## Purpose
`always_on/live.py` runs the app on the Mac's speakers and microphone. Do the right things happen before axel
tries it?

## Method
`python -m noise_cancelling.always_on.rehearse_live` and `tests/test_always_on_live.py`. The real rig, audio
callback, player and speaker test run in made-up time (`made_up_mac.py`): each speaker reaches the microphone 150 ms
later, and a second way makes a dead spot at 150 Hz. Hums at 100 and 150 Hz, profile MacBookPro18,3. The ears need
the profile's guess, off by 1.2 times and 0.3 rad.

## Results
| Part | 100 Hz at the ears | 150 Hz (dead spot) |
| --- | --- | --- |
| hums alone, half strength | -4 dB | left alone |
| after `y` | -10 dB | left alone |
| made-up music, then `flite` talk | -10, -15 dB | left alone |
| `o`, then on again | 0, -10 dB | left alone |
| Mac moved (1.8 times louder, 2 ms later) | silenced, listens alone, stops within 6 s | |

- Loud noise during the speaker test: the two tests disagree and it tries again 20 s later.
- A stall: silent, tests again, carries on.
- One step of the app takes 0.02 s, 0.7 s at most (finding new tones), on a cloud core.

## Limits
The decibels show that the logic works, not what a room gives: the made-up microphone hears the speakers
exactly as tested. No camera: it does not go quiet for an empty chair. The speaker test and the dead-spot rule have
not met a real MacBook. The runaway stop here is its own: the same limit (1.6 times, 3 readings) as ear mode's,
then 2.5 s of silence to tell the room's own sound from ours. The speaker limits are unchanged (volume at most 75,
anti-tone at most 0.06).

## Decision
`promote` to a real try.

## Next Step
A steady 150 Hz tone from the other Mac, `python scripts/always_on.py`, `o` to compare.
