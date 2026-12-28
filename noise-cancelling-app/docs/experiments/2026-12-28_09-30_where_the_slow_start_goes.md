# Experiment: where the 22 and 40 seconds of a start go

## Status
- `done` (the real Mac's logs `faster-start-20261228-0906.zip`, and a replay on the made-up Mac). The change has not
  run on a Mac.
- Start time: 2026-12-28 09:13 UTC. End time: 09:30 UTC.

## Where the time went, app seconds
| what | 120 Hz | 100 Hz |
| --- | --- | --- |
| listening before the hum was taken | 0 to 16.1 | 0 to 16.1 |
| one-turn check | 17.5 to 20.8 | 16.1 to 19.3, refused |
| whole speaker test | | 19.3 to 38.6 (3 rounds) |
| fade in | 22.1 to 23.5 | 39.9 to 43.9 |

The quick way to take a hum asks it to be 15 dB above everything from 40 to 1000 Hz. A 49 Hz sound sat 11 to 15 dB
below these hums, so the 16 s listening ran every time.

## Why 100 Hz was heard at 0.67 of the saved size
| reading of the two speakers at the Mac | size | angle |
| --- | --- | --- |
| `phone_beside`'s test (saved) | 0.157 | |
| the one-turn check, about 2 minutes later | 0.106 | -172 |
| the whole test, right after | 0.124, standard error 13% | 177 |

This morning the same test had a standard error of 4%. The 100 Hz hum was wavering, and one turn reads a wavering hum
with an error of about a third. Nothing shows a changed room: 13.6 and 11.8 dB at the phone followed.

## Changes
- At a saved pitch a hum that holds for 2 s is taken, whatever else sounds.
- The check takes only the timing from its turn and the size from the saved setting. It is one turn without the quiet
  turn after. It is refused if the turn's two halves differ by more than half of what was heard, or the size is off
  by more than 2 times.

## Replay
`made_up` with the real delay (0.94 s), the hum at 100 or 120 Hz, 49 Hz 14 dB below, a saved setting, 8 seeds each:
before, more than 4 dB quieter at the made-up ears at 21.9 s; after, at 6.8 s and full at 7.8 s (one seed of 24, with
the strongest wavering, was full at 15.8 s). The logs hold no audio, so this replays their levels, not their sound.
The real launch adds its own second or so.

## Found on the way, not changed
While playing, the path is supposed to be corrected from what the Mac hears. It has not happened since the large sound
buffer: the delay of 0.94 s is longer than a 1.3 s step leaves time for, and no run of today has a single correction.
The made-up Mac makes 8 in 45 s at 0.15 s delay and none at 0.94 s. Turning it on changes what plays, and no log
shows whether it would help, so it needs its own test.
