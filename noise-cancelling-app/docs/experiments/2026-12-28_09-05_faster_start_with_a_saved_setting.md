# Experiment: a faster start at a saved pitch, and why 100 Hz got less

## Status
- `done` (saved real runs and the made-up Mac). The faster start has not run on a Mac.
- Start time: 2026-12-28 08:52 UTC. End time: 09:05 UTC.

## Purpose
On the Mac (`kept-setting-20261228-0842.zip`) always-on reached its drop 14 to 20 s after launch even with a saved
setting, and 100 Hz got 4.7 dB at the phone against `phone_beside`'s 7.1.

## Where the time went
About 5 s listening, 9 to 13 s testing the speakers (the sound takes 0.94 s from speaker to microphone, so each turn
takes 1.4 s), 2.5 s fading in.

## What holds through a new start
`phone_beside`'s paths to the Mac against always-on's own test a minute or two later:

| hum | left speaker's share | right speaker's share | size of both, always-on / beside |
| --- | --- | --- | --- |
| 100 Hz | 0.53 at 5 deg, 0.56 at 8 | 0.47 at -6, 0.46 at -10 | 1.07 |
| 120 Hz | 0.60 at 9 deg, 0.58 at 11 | 0.42 at -13, 0.44 at -15 | 0.93 |
| 150 Hz | 0.74 at 9 deg, 0.75 at 10 | 0.30 at -23, 0.30 at -27 | 0.91 |

The shares and size hold. The common timing does not (-170 against -97 degrees at 150 Hz).

## Change
- The share and size are saved with the setting. At a saved pitch the hum is taken after 2 s (was 4) and tested with
  one turn of both speakers, which finds the timing. If the turn disagrees with itself or hears the speakers more
  than a third weaker or stronger, the whole test runs as before.
- On the made-up Mac with the real delay: full strength after 9.9 s, against 16.3 s without a saved setting. On the
  real Mac this morning the same stretch took 21 s, so about 12 s is the expectation there.

Settings saved before this change have no shares, so they get the whole test until `phone_beside` runs again.

## 100 Hz
The saved setting predicts that the Mac microphone hears about half the hum (-6 dB) while it plays. It heard 0.0009 to
0.0018 of a hum of 0.0040, which is at or below that. At 120 and 150 Hz prediction and reading also agree. So the
setting was played as saved: the pitch matched to 0.001 Hz, and level and timing show no fault. The phone figure is
one 4 s reading at each of on and off, ten seconds apart, and `phone_beside`'s own two readings at 100 Hz were 6.1
and 8.1 dB. The logs cannot separate this from a real shortfall; several off and on rounds at the phone would.
