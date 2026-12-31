# Experiment: how near its limit is always-on on recorded hums (simulated)

## Status
- `done` (simulation only)
- Start time: 2026-12-31 about 17:00 UTC
- End time:   2026-12-31 about 17:20 UTC (note written afterwards, from the printed results)

## Purpose
axel asked to keep optimizing until close to the physical limits. Where is always-on farthest from them?

## Setup
`scripts/simulate_always_on_sounds.py`: the recordings in `sounds/` as the room of the made-up Mac, 0.94 s delay,
nothing known from before, aimed at the microphone. Drop in 90 to 160 Hz over the last 30 s of 90. The limit takes the
three loudest tones of each second out with hindsight; a steady tone can beat it. This is at the Mac's microphone:
what the ears get depends on the guess for the ears, which no simulation here can judge.

## Result
| Recording | App | Limit | Within 3 dB of settled at |
|---|---|---|---|
| buzz-150Hz | 45 dB | 33 dB | 26 s before, 14 s after |
| glide 120 Hz | 24 dB | 24 dB | 19 s |
| buzz-pump-100Hz | 9 dB | 10 dB | 14 s |
| transformer-120Hz | 10 dB | 14 dB | 22 s |
| machine-hum-120Hz | 7 dB | 10 dB | 34 s |
| freezer, fridge, fan, vent (little or nothing in the band) | 0 to 2 dB | 3 to 5 dB | - |

## What changed
A hum's own overtones no longer count as other sounds, so one with overtones is taken after 4 s instead of 16 s.

## Next
Time to start on several hums at once, then the depth on the transformer and machine hums.

## Second step: several hums, and noise that looks like a tone
- The app now keeps listening through the speaker test, so hums it has not taken yet need not wait 16 s again after it.
- A pitch is taken only if at least 0.7 of what is heard there was already there 2 s before. A peak in the bathroom
  vent's rush scored 0.45 and was played on; the real hums scored 0.85 or more.
- The recorded-hum table is the same or within 0.1 dB, except that the transformer now settles at 32 s instead of
  22 s: a third, weak pitch is taken later and disturbs the other two while it is tested. That is the next thing to fix.

## Third step: what the delay allows (about 17:30 to 17:45 UTC, throwaway script)
Each second's three loudest tones were taken from a stretch of 1 to 8 s ending one delay before it, and subtracted:
roughly what any method can do that predicts steady tones that far ahead. Best of the four stretches, 90 to 160 Hz:

| Recording | 1.0 s ahead | 0.2 s ahead | App at 0.94 s |
|---|---|---|---|
| buzz-pump-100Hz | 9.5 | 9.5 | 9.1 |
| machine-hum-120Hz | 6.5 | 7.7 | 7.2 |
| transformer-120Hz | 9.4 | 11.0 | 9.5 |
| freezer-buzz-196Hz | 1.9 | 2.0 | 1.5 |
| glide 120 Hz | 22.6 | 26.6 | 24.0 |

So at its delay always-on is at the limit at the microphone. A shorter delay would give 1 to 2 dB on some hums, and in
`simulate_recovery.py` it starts a new tone in 9 s instead of 14 s (kept tone: 5 s instead of 6 s). The big buffer
that sets the delay was chosen against stalls on the real Mac, so only a real run can say whether it can go.

Listening 8 or 10 s instead of 16 s before taking several hums was tried: 8 s lost 6 dB on the transformer, 10 s gained
nothing clear. Kept at 16 s.

## Added to the real test
4. Run once more with `--no-big-buffer` for 3 minutes. The log says whether the sound stalled; no listening needed.
