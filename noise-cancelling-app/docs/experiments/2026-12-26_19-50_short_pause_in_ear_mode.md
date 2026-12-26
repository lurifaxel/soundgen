# Experiment: ear mode starts cancelling after a pause of under two seconds at each ear

## Status
- `done` in simulation, 2026-12-26. Not yet checked by cancelling on the Macs.

## Method
Ear mode now measures each ear from 1.9 s of the phone's raw sound while the speakers take turns
(`live_ears_raw.py`), in place of the long holds. Tested in the made-up room and on the fake desk through the real
phone server.

## Results
More than 10 dB at both ears in the made-up room. On the real Macs `scripts/raw_hold.py` predicted 24 dB from
1.5 s (worst tenth 18), but short holds there have predicted more than the air gave (3 readings: 20 dB predicted,
9 on the air; 4 readings: 19 and 15).

## Limits
One head position, so the camera no longer moves the aim with the head; `w` sweeps for that. The pause is not yet
checked by cancelling.

## Decision
`tune`.

## Next Step
With the phone propped: `python scripts/live_cancel.py --ears --unattended 30 --volume 55`, then the same with
`--pause 3`. If 1.9 s gives much under 15 dB on the air, raise the default.
