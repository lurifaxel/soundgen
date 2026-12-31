# Experiment: which sound buffer for always-on (real Mac probe and simulation)

## Status
- `done`. 2026-12-31, about 21:20 to 21:45 UTC. Written afterwards. The probe ran in the testing thread; nothing was
  played here.

## Purpose
The real Mac stalled in tonight's sitting. Keep the small buffer (0.2 s delay) or take the large one (0.94 s)?

## Real Mac (`scripts/stall_probe.py --tone 173`, 30 s each; table passed on by the testing thread)
| Buffer | Idle | Busy (every 0.1 s: numpy readings and plain Python holding the lock) |
|---|---|---|
| small (sounddevice defaults, 512 samples seen) | 0 stalls | 32 stalls, 15 blocks with input overflow |
| large (2048, 0.25 s) | 0 stalls | 0 stalls |

The sitting's own stalls lost no sound, so they may be another fault; the large buffer is untried against them.

## What the short delay is worth (made-up Mac)
The 74 recordings of the yardstick run (`2026-12-31_19-15`): 0.30 dB(A) on average at 0.18 s, 0.26 at 0.94 s; 8
recordings get 1 dB or more either way; 3 dB or more: 2 against 1. A new tone takes about 14 s instead of 9, a kept
one 6 instead of 5. The brief speaker check of short delays does not run at 0.94 s.

## Decision
The large buffer is the default of `scripts/always_on.py`; `--no-big-buffer` tries the small one. Ear mode and the
Quiet window are unchanged: they still open the small one. The large one would need more than a flag there, as
`mac_audio` believes no delay over 0.6 s from the stamps, and the follower has not been tried at 0.94 s.

## Next Step
The sitting's `new tone` line. A middle buffer only if the wait bothers.
