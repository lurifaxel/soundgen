# First tries of live mode with ears: the Mac's sound stalled

Written afterwards, from the events of `runs/live-ears/20261226-160911-672444` and `20261226-160938-116384`.

## Status
- `done`. Run by the "Run experiments with both Macs" thread: `live_cancel.py --ears --unattended 180 --volume 55
  --max-tones 1`, 150 Hz from the other Mac, at commit `b3d1285`. No camera (unattended never opens it).

## Results
No gain was measured. Both runs stopped on one stall each: the first about 11 s into the run, during the first
ear hold; the second about 33 s in, on the first correction at the ears. Each was a jump in the stream's
timestamps (`audio_slip`); the sound system reported no lost audio. The cause is not known.

## Decision
`tune`

## Conclusion
One stall must not end a session. It now falls silent, plays the speaker test again, turns the measured paths by
what changed, and carries on (tested in the made-up room only). Camera faces are now looked for at most 12 times a
second; what that saves on the Mac is not measured.

## Next Step
The same command again.
