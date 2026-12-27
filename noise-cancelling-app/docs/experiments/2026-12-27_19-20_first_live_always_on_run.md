# Experiment: first live always-on run

## Status
- `done`. 2026-12-27, about 18:19 to 18:21 UTC. Run by the user; read from the saved run.

## Purpose
Does `scripts/always_on.py` find a real tone, test the speakers and quiet it, with nothing measured at the ears?

## Method
150 Hz from the other Mac at volume 60. `python scripts/always_on.py`, main at ec89a4f.
Run `runs/always-on/20261227-181931-635079`.

## Results
Seconds from the start.

| Seconds | What happened |
| --- | --- |
| 18 | took the hum, 150.00 Hz, -47 dBFS at the MacBook |
| 18 to 38 | speaker test passed (the two tests 0.06 apart) |
| 39 to 53 | soft anti-tone, up to 0.021 of full scale, steady (phase 147 to 175 degrees) |
| 54 | `y`: full strength, 0.041, and the phase swung |
| 57 | the Mac's sound stalled; silent, then tested again |
| 80 to 99 | anti-tone 0.013 to 0.033, its phase wandering from one second to the next |
| 100 | `o`: off |
| 101 | a second stall; on again, but nothing was played before `q` at about 104 |

- No hum was left alone and `n` was not pressed. The log has no predicted drop.

## What the listener said
"It got quite low on it's own actually. But the test sounds were super weird, and quite loud. And I didn't
understand what it was supposed todo when pressing y, i got new calibration tones and some crackling"

## Limits
No microphone at the ears. One run, one tone. The causes below come from the log and simulation, not from a
second real run.

## Decision
`tune`

## Conclusion
The soft stage quieted the hum by ear. Read afterwards:

- Wandering at full strength: the anti-tone is louder at the MacBook than the hum, so a path that differs while
  playing from the speaker test (15 to 30% in earlier notes) leaks into the hum estimate, which fell from 0.0042 to
  0.0025. A simulated copy with that error did the same.
- Crackling: the command jumped once a second with no crossfade, and `y` doubled it at once.
- New tones after `y`: a stall at 57 s threw the speaker test away. `y` did not ask for it.
- Stalls, a guess: one step of the app took up to 670 ms on 48 kHz sound (timed in the container, 52 ms at
  4 kHz), which may have starved the audio callback.

## Changes and rehearsal (simulated)
- The hum is held while the anti-tone fades in or grows, and the path is corrected from the change at the
  microphone. A stall or volume change keeps the speaker test.
- Commands crossfade over 0.1 s; `y` ramps over about 4 s and says what it does.
- The app listens at 4 kHz and logs stream stalls.
- The 18 s chord of 7 pitches is replaced by about 10 s of one speaker at a time at the hum's pitch, starting at
  a fifth of the loudness.
- The predicted drop is logged and printed.

The same sequence on the made-up Mac (hum 0.0042 at 150 Hz, path changed by 30%, `y`, a stall, `o` twice with a
stall, `n`), at its made-up ears: -4 dB soft, -3 with the changed path, -10 after `y`, back to -10 within 8 s of
each stall with no test, 0 when off and after `n`. These decibels show the logic, not a room.

## Next Step
One more real run with the same tone. Listen for: loudness of the test, crackling, and whether `y` is quieter.
