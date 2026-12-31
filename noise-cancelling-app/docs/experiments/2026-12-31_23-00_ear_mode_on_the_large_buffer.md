# Experiment: ear mode on the large sound buffer (simulation)

## Status
- `done` in simulation, 2026-12-31, about 21:40 to 23:10 UTC. Nothing was played. The real check is in `real-tests.md`.

## Question
On the real Mac ear mode stalled 5 times with the small buffer while following every 0.1 s, and gave no result. The
large buffer had no stalls in a busy probe (`2026-12-31_21-45_which_sound_buffer.md`) but is heard 0.94 s late. Can
ear mode work there, and what does it cost?

## Following at longer delays, on 32 fridge recordings (made-up desk, mean dB(A) at the ears)
| Delay | Following every 0.1 s | Following every 0.6 s |
| --- | --- | --- |
| 0.19 s | 1.63 (17 at 1 dB or more) | 0.53 (6 at 1 dB, 2 at 3 dB, worst -0.8) |
| 0.40 s | 1.25 (11) | 0.54 (6, 2, worst -0.4) |
| 0.94 s | -1.78, louder (0; worst -5.4) | 0.31 (5, 2, worst -0.7) |

So every 0.1 s keeps the small buffer, and every 0.6 s loses little on the large one. Every 0.6 s here includes the
longer waits below; it then corrects about every 1.35 s.

## What had to change for 0.94 s
- After a new command, each wait and each phone reading takes the extra 0.75 s. Only ear mode: `always_on` works out
  its own waits.
- The silent level at the phone was read at once after silencing: it waits too.
- The raw hold: the Mac is read that much later in its silent turns, the recording is longer, and both its delay search
  and the two parts it compares reach further.
- Delays up to 1.5 s are believed from the sound system's stamps (was 0.6).

## Rehearsal (`tests/rehearsal.py`, the whole app against a made-up desk, camera and phone)
All 9 pass with the large buffer heard 0.94 s late. The full run has a stall as tonight's (stamps jump 15 ms, nothing
dropped): it says so, tests the speakers again and cancels again. The made-up phone measures as before (37 dB held,
27 to 30 dB playing). A run takes longer (limit raised from 100 to 180 s).

## Not shown
Whether the real Mac stalls on the large buffer while ear mode, the camera and the phone server all run. The made-up
desk's input is not late as a real large buffer's is. The runaway stop and space act about 0.75 s later; the volume
limit is unchanged.

## Next Step
The sitting's hum line (its "without" half is now this), when hardware is on again.
