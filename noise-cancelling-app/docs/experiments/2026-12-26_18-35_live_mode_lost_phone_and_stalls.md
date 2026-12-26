# Experiment: two of axel's runs that failed, read from the logs

Written afterwards.

## Status
- `done`. 2026-12-26.

## Results
- `runs/live-ears/20261226-182153-860769`: crashed. A second `web_phone.py`, started at 18:22:09 UTC, stopped the
  running server, and the phone's recording never arrived.
- `runs/live-ears/20261226-182259-698158` (five positions, camera on): quiet at the phone 25 to 30 dB, then the
  Mac's sound stalled 5 times in two minutes and the calibration gave up at the first head position. The next run,
  `--positions 1` without the camera, had no stalls and the ears took over for about 65 s. That the camera work
  stalls the sound is likely, not shown.

## Change
`web_phone.py` leaves a running server alone. Live mode waits for a phone that stops sending. Tested in
simulation only (`tests/test_phone_gone.py`).

## Next Step
The camera in its own process.

## Then
The camera now runs in its own process (`see/apart.py`), and a stall during the holds redoes one ear. A bug made
every stall at the first head position start the whole calibration over. Simulation only; whether the stalls are
gone is for a run on the Mac with the camera.
