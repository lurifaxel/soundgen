# Experiment: how fast always-on starts from a kept setting, on the real Mac

## Status
- `done`. 2026-12-28, 09:06 to 09:12 UTC. Run unattended; written from the saved results.

## Purpose
With PR 406, how soon is always-on at full strength from a kept setting, and how much quieter is it then?

## Method
For 120 and 100 Hz from another Mac, the phone where the head usually is: `phone_beside.py --yes --seconds 60`, then
`always_on.py --no-camera --seconds 90 --expect <Hz>`, switched off and on three times, with 4 s readings at the
phone. Drops are against the median of the three readings with it off. main at 83daaac.

## Results
| Tone | phone beside | quick "set before" start | playing from | quieter at the phone |
| --- | --- | --- | --- | --- |
| 120 Hz | 9.6 dB | yes | 22 s | 11.9, 12.1, 12.3 dB |
| 100 Hz | 9.4 dB | refused after 19 s | 40 s | 13.6, 11.8 dB |

- At 100 Hz the quick check heard the speakers at 0.67 of the kept size; it accepts 0.75 to 1.33. The full test ran
  instead.
- At 120 Hz the readings at 5, 9, 13 and 19 s showed -0.3, -0.4, -0.3 and 1.2 dB.
- Off and on kept the drop. No stalls.

After PR 410 (09:17 to 09:21 UTC), always-on alone, two runs per tone, the phone not moved, `y` pressed at 20 s.
Seconds are from starting always-on; drops are against one reading with the anti-tone off.

| Run | quick start | 6 dB quieter by | at 11 to 17 s | at 21 s |
| --- | --- | --- | --- | --- |
| 120 Hz, 1 | yes | 11 s | about 9 dB | 10.7 dB |
| 120 Hz, 2 | yes | 10 s | about 9 dB | 10.2 dB |
| 100 Hz, 1 | yes | 10 s | about 9 dB | 13.0 dB |
| 100 Hz, 2 | yes | 11 s | about 7 dB | 10.2 dB |

- No refused quick start and no stalls. All four played from 6 s.
- At 6 to 7 s, while the speakers were checked, three of the runs were 2 to 3 dB louder or quieter than without.
- The last step up came after `y`: without it the sound stays at the first, lower strength.

## Limits
One run per tone, the phone and the Mac not moved between measurement and use. Nothing heard or measured at the ears.

## Decision
`adapt`

## Conclusion
The kept setting gives about 12 dB at the phone at both tones. The quick start does not always pass its own check, and
even when it does, full strength takes over 20 s.

## Next Step
Find why the speakers were heard weaker at 100 Hz than at the measurement, and where the 20 s go.
