# Experiment: rehearsing the one sitting of real tests

## Status
- `done` (made-up input only; no hardware, nothing played or recorded). Cloud container, 2026-12-31, about 18:25 to
  18:50 UTC. Written afterwards.

## Purpose
axel: real tests wait until at least 1 January; do what software can, and keep track of what needs the hardware.

## What changed
`scripts/real_tests.py` now runs every check that needs nobody and then the ones that need the person
([the list](../real-tests.md)), with `RealTests.command` and, for the other Mac, `Player.command`.

## Results
- `tests/rehearsal.py`: 9 of 9 passed, the two camera runs only after installing this container's missing EGL
  libraries.
- `scripts/iphone_mic_check.py --rehearse`: every question passed.
- `tests/test_real_tests.py`: 5 passed, with a made-up player, phone and commands.
- `web_phone.py --hosted` started and showed its address.

## Limits
The sitting as a whole has not run on a Mac: the order, the two `.command` files, the other Mac's address
(`axels-MacBook-Pro-for-Steep.local`, from earlier notes) and the pass limits are untried.

## Decision
`keep`.

## Next Step
When axel says the hardware is ready: run it.

Later the same day: axel said the iPhone is old, so the iPhone microphone step was taken out of the sitting.
The native Mac app (PR 466) was then added as an unattended step, tried only with a made-up command.
axel asked for it to be quicker: the delay figure left the sitting, the Mac app is built during the set-up, and the runs were shortened.
