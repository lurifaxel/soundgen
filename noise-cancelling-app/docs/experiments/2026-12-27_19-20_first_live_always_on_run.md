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
Done: see the second run below.

## Second run, after the fixes
2026-12-27 19:53 UTC, main at 2cdd725, same tone, run `runs/always-on/20261227-195221-335342`. Read afterwards.
The listener: "tone off. It was good".

| Seconds | What happened |
| --- | --- |
| 18 | took 150.00 Hz, -47 dBFS |
| 26 | speaker test done, nothing left alone |
| 28 to 44 | soft anti-tone, up to 0.016; the wave within 7 degrees of one timing |
| 45 | `y`: up to 0.032, steady to 53 |
| 54 to 58 | the hold ended; the wave moved about 12 degrees and shrank to 0.025 |
| 59 to 63 | off |
| 65 on | on again, 0.034, at the same timing as before off |

- No stall, safety stop or `n`. The predicted drop is logged per second (`expected_db`): -10 dB after `y`.
- The logged command angle jumps from about 155 to -121 degrees after off and on. It is referenced to the start of
  the run at the current pitch estimate; told at 150 Hz the wave is at -152 before and -151 to -154 after.
- The move at 54 s: the path corrected during `y`'s hold went from 0.22 at 63 degrees to 0.30 at 74, mostly in
  its last reading, which counts 60%. A guess: single 0.6 s readings are noisy, so average them all.
- The command referenced path and the sound at the ears were not measured.
