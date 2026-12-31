# Experiment: always-on recovers by itself after the Mac or a hum changes (simulated)

## Status
- `done` (simulation only; no real hardware, which is away since 2026-12-30)
- Start time: 2026-12-31 about 15:30 UTC
- End time:   2026-12-31 about 16:20 UTC (note written afterwards, from the saved results)

## Purpose
axel asked to optimize what we have as far as possible. Always-on should recover by itself when something changes.

## Hypothesis
A speaker path that no longer holds shows as a hum that is lost again and again while it is still there, or that seems
to grow. Forgetting the path then and checking the speakers anew brings the drop back without the listener.

## Setup
- `scripts/simulate_recovery.py`: the made-up Mac at 0.94 s delay, one 100 Hz hum, changes made 30 s in.
- Metric: seconds after the change until the drop is back above 6 dB for 3 s, at a spot where a kept setting is exact.

## Result
| Change | Before | After, kept setting / new hum |
|---|---|---|
| Mac moved a little | never back | 29 s / 40 s |
| Mac moved a lot | never back | 14 s / 14 s |
| Mac turned | never back | 14 s / 15 s |
| Hum's pitch jumps 2 or 3 Hz | never back at 2 Hz | 26 to 33 s |
| Hum stops for 20 s | 2 s | 2 s, no check anew |
| Louder, softer, timing jump | 0 to 10 s | unchanged |

Nothing was stopped by the runaway stop. In the rehearsal the moved Mac ends 10 dB down instead of 0 dB.

## What changed
`always_on/recover.py`: two losses in a minute of a hum still there, or one strike of the growth guard, forget that
path and check the speakers anew. A weak leftover tone beside a moved hum is let go. The growth guard, its strikes and
the volume limit are unchanged.

## Limits
The made-up Mac is simpler than a room: one microphone spot, steady hums. A real moved Mac also changes what the ears
hear in a way no check at the Mac's microphone can see.

## Next
Start faster. Then one short real test: start with a kept hum, move the Mac a hand's width, listen for 40 s.
