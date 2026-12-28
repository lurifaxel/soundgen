# Experiment: always-on starting from the setting the phone measured, on the real Mac

## Status
- `done`. 2026-12-28, 08:42 to 08:51 UTC. Run unattended; written from the saved results.

## Purpose
Does the setting kept by phone beside make always-on alone cancel where the phone lies?

## Method
For 150, 100 and 120 Hz from another Mac, the phone where the head usually is: `phone_beside.py --yes --seconds 60`,
then `always_on.py --no-camera --seconds 60 --expect <Hz>`. Readings at the phone 8, 15, 27 and 37 s after starting
always-on, the last with it switched off. main at e2335a9.

## Results
Quieter at the phone than with the anti-tone off, one run each:

| Tone | phone beside | always-on with the kept setting | always-on before it (same morning) |
| --- | --- | --- | --- |
| 150 Hz | 7.8 dB | 19.6 dB | 1.4 dB |
| 100 Hz | 7.1 dB | 4.7 dB | 2.0 dB |
| 120 Hz | 11.3 dB | 13.9 dB | -0.3 dB |

- always-on took each tone, was playing 14 to 20 s after it started and played on; no stalls.
- At 8 and 15 s the readings showed little: it had not started playing or was still fading in.

## Limits
One run per tone. Each always-on figure is one 4 s reading. Nothing was measured or heard at the ears, and the phone
and the Mac did not move between the measurement and the use.

## Decision
`keep`

## Conclusion
The kept setting carries over a new start and gives far more than always-on's own aim. At 100 Hz it gave less than
phone beside had.

## Next Step
Try it with the head where the phone lay, and after moving the phone, to see how far it holds.
