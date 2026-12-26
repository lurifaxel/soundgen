# Experiment: axel tries ear mode, with and without the camera

## Status
- `done`. 2026-12-26, axel at the main Mac, the phone as microphone. Read from the saved logs afterwards.

## Purpose
axel's first tries with the quiet spot moved from the phone to their ears.

## Method
`live_cancel.py --ears --volume 55`, a 150 Hz tone from the other MacBook at volume 60. Runs in `runs/live-ears/`.

## Results

| Run | Options | What happened |
| --- | --- | --- |
| `20261226-181826-035881`, `20261226-182153-860769` | camera, 5 places | stayed at the phone. The second ended when another `web_phone.py` was started and shut down the running one |
| `20261226-182259-698158` | camera, 5 places | never finished the first place: the Mac's sound stalled 5 times in two minutes and ear mode gave up |
| `20261226-182728-126434` | `--positions 1 --no-camera` | no stalls; the ears took over for about 65 s. No check, so no figure at the ears |
| `20261226-183220-479185` | `--positions 1 --no-camera` | check invalid: the tone stopped during it (-15.7 dB, rounds 1.3 and -19.6) |
| `20261226-183751-590165` | `--positions 1 --no-camera` | check at the ears: **left 10.4 dB** quieter (10.0, 10.9), **right 6.8 dB** (5.4, 8.8). No stalls |

- At the phone before moving to the ears, 150 Hz was mostly 10 to 40 dB quieter and dropped when the phone was moved.
- With the camera, the face was read about 10 times a second and the phone's marker was placed 3 to 4.5 cm from the ear.
- The tone stopped because the player on the other Mac was a background program of an idle session and was shut down
  after an hour.

## Limits
One check that counts, one pitch, the phone held by hand, no camera to confirm where it was. That the camera work
starves the sound and caused the stalls is a guess from the one run with it against two without; not measured.

## Decision
`tune`

## Next Step
Run the camera outside the sound's process, or look less often, and compare stalls with and without it.
A second `web_phone.py` should not be able to cut off a running session.
