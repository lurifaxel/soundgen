# Recorded noises to play

Ten to thirty second loops that join up (`play/loop.py`), from freesound.org, all CC0 (public domain).
Play them with `python3 scripts/noise_player.py`. By default it plays random pieces of the original recordings
(`originals/`), so that the sound never repeats exactly; untick the box to play a loop.

| File | Original | By |
| --- | --- | --- |
| `fridge-hum-195Hz.wav` | [Fridge Humming](https://freesound.org/s/501131/) | derjuli |
| `transformer-120Hz.wav` | [power transformer in basement](https://freesound.org/s/648726/) | itinerantmonk108 |
| `freezer-buzz-196Hz.wav` | [Fridge Freezer Buzz](https://freesound.org/s/593986/) | mincedbeats |
| `machine-hum-120Hz.wav` | [low_machine_hum](https://freesound.org/s/587617/) | Foxicity |

`buzz-150Hz.wav` is made, not recorded (`scripts/make_buzz_wav.py`): 150, 300 and 450 Hz over a faint hiss, for
showing what ear mode can do. It always plays as a loop. The three recordings can lose only about 4 to 5 dB(A).

`buzz-pump-100Hz.wav` is made, not recorded: 100 and 200 Hz over a rush, with the levels and third-octave shape of a
small pump, and no recorded sample. Ear mode fades its 100 Hz tone by about 12 dB in simulation.

`bathroom-vent.wav` ([180408_BathroomVent_ST](https://freesound.org/s/440122/), blaukreuz) and `bathroom-fan.wav`
([bathroom-fan1](https://freesound.org/s/124284/), alienistcog), both CC0, are a fan's rush with no tone to
cancel: for trying the masking (`Mask.command`) against.

Why these three: [the note](../docs/experiments/2026-12-26_11-05_recorded_hums_for_testing.md).

`machine-hum-120Hz.wav` is the one for comparing with and without `live_cancel.py --continuous`
(`scripts/compare_following.py`, part of `scripts/real_tests.py`): its tones drift.

`glide-120-to-120.2Hz.wav` is made, not recorded: a tone that rises evenly from 120.0 to 120.2 Hz over one minute and
falls back over the next, so that it loops without a jump. For testing how well a drifting hum is followed.
