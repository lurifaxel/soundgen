# Would less delay, or the Mac's microphone, take more off the recorded hums? (simulated)

## Status
- `done`. Analysis of the three recordings in `sounds/`; nothing played or recorded.

## Purpose
[Several tones](2026-12-26_13-00_live_whole_hum_replayed.md) left the fridge with no gain, apparently for delay.
What could a faster phone loop give, or the Mac's own microphone following the noise while the phone trims the
aim (axel's question of 25 December)?

## Where the time goes now (from the code, not measured)
One correction about every 1.2 s: 0.7 s set waiting after a command (`MARGIN_SEC`), a 0.4 s phone window that
must start after that wait, then up to 0.13 s until the phone reports and the Mac polls. The sound itself takes
about 0.26 s from command to microphone, so the 0.7 s wait is mostly room for Wi-Fi.

## Method
`python -m noise_cancelling.simulate_delay`: each main tone read in windows, guessed ahead by linear prediction
or held, and taken from the recording. An upper bound: perfect speakers and aim. The Mac's microphone with its
own output taken out is this with 0.26 s (the stream's round trip) from reading to sound. A 30% wandering error
in the aim cost 0.3 dB or less.

## Results, dB(A) quieter on the whole sound, 0.2 s window
| Reading to sound | fridge held | fridge predicted | freezer predicted | transformer predicted |
| --- | --- | --- | --- | --- |
| 0 s | 4.2 | 5.0 | 2.5 | 3.5 |
| 0.1 s | 2.7 | 4.1 | 2.5 | 3.4 |
| 0.26 s (Mac microphone) | 1.2 | 2.6 | 2.5 | 3.4 |
| 0.4 s | 0.5 | 1.8 | 2.5 | 3.4 |
| 1.0 s | -1.5 | 0.5 | 2.4 | 3.3 |

Live mode in replay today: fridge -0.5, freezer 1.8, transformer 3.5.

## Conclusion
Freezer and transformer have nothing left worth taking. The fridge could gain about 3 dB(A) at best, and only
with both prediction and a new loop, either the Mac's microphone or a phone loop that knows what was playing when.
A desk would give less. [On two noises recorded in the room](2026-12-26_10-44_how_much_of_two_noises_is_predictable.md)
less delay also added little (2.6 to 3.2 dB).

## Decision
Not built: one recording of three, at most about 3 dB, is not worth the second loop.

## Next step
Gains now have to come from a noise with steadier tones, more speakers or a microphone nearer the noise.
