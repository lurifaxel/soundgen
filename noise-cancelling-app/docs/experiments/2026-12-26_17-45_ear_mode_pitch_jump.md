# Experiment: why ear mode's anti-tone came back at the wrong phase

Written afterwards, from the saved events of runs made by another thread.

## Status
- `done`. 2026-12-26. Read from logs; the fix is tested in simulation only.

## Purpose
In the steady follower's 100 Hz run (`runs/live-ears/20261226-172418-558677`), the quiet held for three minutes
(14.7 dB) and was lost each time the anti-tone was switched back on (-0.7 dB, then 0.3 dB).

## Method
Compared the pitch correction ("drift") and the commands in `events.jsonl` with the noise heard in silence.

## Results
- In silence the noise at the MacBook microphone stayed at about -150 degrees and turned about -0.004 rad/s.
- The anti-tone came on at the right phase. At the next reading the drift jumped to 2.2 rad/s (0.35 Hz), later to
  5.4 and -2.4, and the command then turned away from the noise.
- Drift over 0.1 rad/s: 60 of 450 commands in this run, 31 of 445 in `20261226-171857-159866`, 1 of 416 in
  `20261226-164749-153311`.
- The cause is `EarFollower._trim_drift`, which counts whole turns between readings from how much the noise turned
  within a window (its last 0.1 s against the whole). That is noise when the anti-tone is louder than the noise,
  and readings in live mode are 0.6 s apart, so no whole turn can hide there. That it is this counting is read
  from the code and reproduced with made-up readings, not logged directly.

## Change
`SteadyFollower` takes the pitch only from its 10 s fit. `LiveFollower`, used by `--adaptive`, does not count
turns. Both stay within 0.5 rad/s of the calibrated pitch. The guided run is unchanged. The steady follower
stays the default: its failure in this run was this jump, and it showed no slow fade before it.

## Decision
`tune`

## Next Step
On the Macs at 100 Hz, when the phone is free: `live_cancel.py --ears --unattended 180 --volume 55 --max-tones 1`.
