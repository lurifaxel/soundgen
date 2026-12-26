# Experiment: how much of a real household noise can ear mode take away? (simulated)

## Status
- `done`. Made-up desk in made-up time; nothing played or recorded. 2026-12-26, about 21:40 to 22:00 UTC.

## Purpose
Make ear mode take real noise down, not only a pure tone: what does it do on the three recorded hums and on fans,
what is the most any tone canceller could do, and what holds it back?

## Method
`python -m noise_cancelling.simulate_live_ears sounds/*.wav <fan>.mp3`: the real speaker test, `SteadyFollower`
and runaway guard of `--ears` on a made-up desk. Ears measured with 5% path error, head still, speakers never at
their limit. 60 s, scored after 12 s, at the left ear (the right is close). "At most" is the recording with its
steady tones cut out (up to 30, 0.75 Hz either side).

## Results
dB quieter; "A" is the whole sound as ears weigh it.

| Noise | Main tone | Whole, A | At most, A | At most with one tone, A |
| --- | --- | --- | --- | --- |
| made buzz, 150 + 300 + 450 Hz | 32 | 21 | 22.5 | 1.7 |
| the same, ears measured with 15% error | 32 | 18 | | |
| the same, one tone followed | 32 | 1.7 | | |
| transformer (648726) | 12 | 3.1 | 4.7 | 3.4 |
| freezer (593986) | 5.6 | 1.5 | 4.0 | 2.2 |
| fridge (501131) | -3.1 | -1.9 (louder) | 5.1 | 4.2 |
| fan 219247 | 1.7 | 0.1 | 1.7 | 0.5 |
| fan 515859 (air conditioner) | 9.3 | 0.2 | 0.4 | 0.3 |
| fan 440122 (bathroom vent) | -0.4 | -0.2 | 0.9 | 0.2 |
| fan 344713 | 9.5 | 0.0 | 0.1 | 0.0 |
| fan 124284 | no steady tone | | 0.8 | 0.1 |
| fan 336387, tones at 62 and 125 Hz | stopped by the guard | | 16.3 | 6.9 |

- Calibration does not limit it: exact ears give the same figures as 5% off on the recordings, and one quick
  measurement covers all three tones (made-up recording through `ear_from`: 33 to 66 dB predicted for each tone).
- Following does. The recordings' tones swell and turn, and the follower holds them for seconds. A follower that
  also adjusts level (`--adaptive`) does better on the freezer (9 dB at the tone, then the guard stopped it) and
  the fridge (0.5 instead of -3).
- A throwaway ceiling for following the Mac's microphone continuously: with 0.1 s windows and 50 ms to the
  speakers the fridge would give 3.8 dB(A), with 0.3 s and 0.1 s 1.6, with 1 s 0.1. Freezer and transformer stay
  within about 3 and 4.

## Limits
One made-up desk; the recordings are lossy previews, the transformer 10 s looped. Fan 336387 is mostly below what
the Mac's speakers play. No head movement, echo or speaker limit.

## Decision
`promote` the buzz to the real test. `discard` fans with the Mac alone. A faster follower for the fridge is not
built: at most about 4 dB(A), which is hardly a clear difference.

## Next Step
On the Macs: `buzz-150Hz` from the other one, `live_cancel.py --ears`, then `c`.

## Added: no louder than silence
The fridge came out louder because its tone swells and turns faster than `SteadyFollower` follows. It now judges,
over its latest 10 readings, how much of the held tone would have been best, and plays that share (none under 0.4).
Fridge: -1.9 to -0.3 dB(A); buzz, freezer, transformer and fans unchanged. The rest comes before there are readings
to judge by and from the tries after a silence. Rehearsal passed (4 of 4). Not tried on the Macs.
