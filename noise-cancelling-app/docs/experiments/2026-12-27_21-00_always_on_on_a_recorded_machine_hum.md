# Experiment: live always-on on a recorded machine hum

## Status
- `done`. 2026-12-27, about 19:55 to 19:56 UTC. Run by the user; read from the saved run.

## Purpose
The [second run](2026-12-27_20-55_second_live_always_on_run.md) worked on a test tone. Does it work on a real hum?

## Method
`sounds/machine-hum-120Hz.wav` from the other Mac at volume 60. `python scripts/always_on.py`, main at 1b7dc45.
Run `runs/always-on/20261227-195459-150029`.

## Results
The user: "keep getting this \"something else was too loud just then: trying again later\"".

- Found 102.3 Hz (-45 dBFS) and 120.0 Hz (-55 dBFS). Both stayed within about 1.3 dB for the whole run.
- The speaker test failed twice, both times at 102 Hz (26 and 54 s). 120 Hz was not tried and no anti-tone played.
- The run records no numbers for a failed test, only the pitch.

## Limits
About a minute. One hum, one spot.

## Decision
`tune`

## Conclusion
The two tries of the speaker test disagreed by more than the limit (0.25 of the path) while the hum itself was
steady. So the message's "something else was too loud" is probably not the reason.

## Next Step
Save how far the two tries differed, and find out why they do on this hum.
