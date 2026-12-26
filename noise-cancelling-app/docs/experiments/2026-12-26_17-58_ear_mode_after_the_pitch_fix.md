# Experiment: ear mode on the Macs after the pitch jump fix

## Status
- `done`. 2026-12-26, two Macs, the phone as microphone.

## Purpose
Does the quiet now survive the anti-tone being switched off and on (PR 189)?

## Method
`live_cancel.py --ears --unattended 180 --volume 55 --max-tones 1`, the other MacBook playing the tone at volume 60.
Three runs, 17:58 to 18:12 UTC: 100 Hz twice, then 200 Hz. Each checks the phone at 10 s, at 180 s and after
aiming again, with two rounds of on and off per check. The phone page was the one from `claude/fast-loop`.

## Results
dB quieter at the phone (the two rounds in brackets).

| Run (`runs/live-ears/`) | Hz | 10 s | 180 s | Aimed again |
| --- | --- | --- | --- | --- |
| `20261226-175827-693890` | 100 | 9.1 (13.0, 6.5) | 13.1 (15.7, 11.2) | 18.3 (17.5, 19.2) |
| `20261226-180326-071625` | 100 | 18.9 (20.9, 17.7) | 19.8 (23.2, 17.7) | 17.6 (16.4, 19.0) |
| `20261226-180824-408699` | 200 | 4.6 (4.8, 4.4) | 6.3 (6.5, 6.1) | 7.4 (7.5, 7.4) |

No stalls, and all three ended by themselves. No check after an off period lost the quiet, against -0.7 and 0.3 dB
before the fix.

## Limits
One spot, one phone placement, single tones. The 100 Hz runs differ by 10 dB at 10 s and the cause is not known.

## Decision
`keep`

## Next Step
axel tries ear mode with the phone at their ear. Unattended holds are 30 s from now on, 180 s only to test fading.
