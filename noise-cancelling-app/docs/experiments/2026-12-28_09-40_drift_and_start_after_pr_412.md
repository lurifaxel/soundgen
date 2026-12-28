# Experiment: a drifting tone, and the start without pressing y, after PR 412

## Status
- `done`. 2026-12-28, 09:40 to 09:45 UTC. Run unattended; written from the saved results.

## Purpose
After PR 412: how fast is always-on from a kept setting without `y`, and does it follow a drifting hum?

## Method
Always-on alone, the phone where the head usually is, another Mac playing. Starts: 100 and 120 Hz, read at the phone
for 27 s. Drift: `sounds/glide-120-to-120.2Hz.wav`, rising 0.2 Hz per minute, read for 4 s every 10 s and compared
with the anti-tone off before and after, each reading at the tone's pitch of that moment.

## Results
Start, one run per tone, seconds from starting always-on:

| Tone | 6 dB quieter by | at full strength | quieter there | change while the speakers are checked |
| --- | --- | --- | --- | --- |
| 100 Hz | 11 s | about 20 s | 11 dB | none |
| 120 Hz | 10 s | about 14 s | 10 dB | none |

Drift, one run; the two "off" readings differed by 0.5 dB:

| Seconds after start | 10 to 14 | 20 to 24 | 30 to 34 | 40 to 44 | 50 to 54 | 60 to 64 |
| --- | --- | --- | --- | --- | --- | --- |
| Tone, Hz | 120.05 | 120.09 | 120.12 | 120.15 | 120.19 | 120.18, falling again |
| Quieter than off | 2.8 dB | 0.5 dB | 3.7 dB | 5.9 dB | 8.0 dB | 11.6 dB |

- The pitch always-on played stayed within about 0.01 Hz of the tone.
- No stalls and no refused quick start in the three runs.

## Limits
One run each, nothing at the ears. Why the drop was small in the first half of the drift run and grew later is not
known: one run cannot tell drift from the start settling on a moving tone.

## Decision
`adapt`

## Conclusion
The start needs no `y` and no longer changes the sound while checking. A drifting tone is followed in pitch, but the
drop was far below the steady tone's for the first half minute.

## Next Step
Repeat the drift run, starting always-on only after the tone has drifted for a while, and compare with a steady tone.
