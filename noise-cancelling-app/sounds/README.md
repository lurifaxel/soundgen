# Recorded hums to play as the noise

Ten to thirty second loops that join up (`play/loop.py`), from freesound.org, all CC0 (public domain).
Play them with `python3 scripts/noise_player.py`. By default it plays random pieces of the original recordings
(`originals/`), so that the sound never repeats exactly; untick the box to play a loop.

| File | Original | By |
| --- | --- | --- |
| `fridge-hum-195Hz.wav` | [Fridge Humming](https://freesound.org/s/501131/) | derjuli |
| `transformer-120Hz.wav` | [power transformer in basement](https://freesound.org/s/648726/) | itinerantmonk108 |
| `freezer-buzz-196Hz.wav` | [Fridge Freezer Buzz](https://freesound.org/s/593986/) | mincedbeats |

`buzz-150Hz.wav` is made, not recorded (`scripts/make_buzz_wav.py`): 150, 300 and 450 Hz over a faint hiss, for
showing what ear mode can do. It always plays as a loop. The three recordings can lose only about 4 to 5 dB(A).

Why these three: [the note](../docs/experiments/2026-12-26_11-05_recorded_hums_for_testing.md).
