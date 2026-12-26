# Live mode with ears: steadier checks, and aiming again

## Status
- `done` in the made-up room; `planned` on the Mac.

## Purpose
The first run without stalls (`runs/live-ears/`, 16:36 UTC, 150 Hz, phone left in place, reported by the "Run
experiments with both Macs" thread) gained 17.6 and 17.7 dB after 10 s, and 15.6 then 40.1 dB after 180 s in two
checks seconds apart. A hold test had 25 dB after 3 minutes at 150 Hz, and at 100 Hz faded from 25 to 15 dB over
8 minutes with only the MacBook microphone following.

## Changes
- A check switches on and off twice and compares many readings (about 16 on, 6 off) instead of one of each.
- `a` aims again: the speaker test, then one ear measured again; what changed in the noise against the speakers is
  applied to both ears.

## Results (made-up room, `tests/test_live_ears.py`)
With the MacBook microphone coming to hear the noise 25% weaker and turned by 0.4 rad, the check falls under
12 dB; aiming again takes back more than 6 dB. Whether the real fade is of this kind is not known.

## Next Step
`live_cancel.py --ears --unattended 180 --volume 55 --max-tones 1`: it now checks at 10 s and 180 s, aims again,
and checks once more.
