# Experiment: axel tries the one-button user mode, twice

## Status
- `done`. 2026-12-26, axel at the main Mac. Read from the saved logs afterwards.

## Purpose
How far does a first-time user get with `Quiet.command`, and does the second start work without the phone?

## Method
main at 0f2c372 with the volume default changed locally to 70, a 150 Hz tone from the other MacBook at volume 60.
Saved calibrations set aside first.

## Results

| Run (`runs/user/20261226-`) | | Opening to quiet | Saved ears | Built-in L, R (dB) |
| --- | --- | --- | --- | --- |
| `212350-901696` | first time | 63.5 s | none | 23.6, 25.2 |
| `212753-770555` | second start | 19.3 s | reused without the phone | |

- First time: scan and start the microphone done at 21.6 s, phone at the left ear 36.9 s, right 48.9 s, put down 57.7 s.
- No retries, errors or self-switch-offs. Speakers never at their limit. Off and on worked.
- Second start: speaker test 0.003 from the saved one (limit 0.05), noise at the Mac 0.92 times as loud.
- The camera gave nothing in the first run (no head in any reading) and worked in the second (33 of 35). Cause not found.
- axel on the second start: "Not bad, but probably not as good as the first time. Hard to tell though". Neither
  run has a figure for the second start.
- A window opened before the tone was on said it heard no hum. It was probably closed by the helper's clean-up of its
  own test window, which matched processes by name.

## Limits
One user who knows the project, one pitch. The second start came 3 minutes after the first. No independent check.

## Decision
`keep`

## Next Step
Find why the camera saw nothing the first time. Try a second start hours later and after the Mac has been moved.
