# Experiment: always-on against the phone beside the head, with nobody there

## Status
- `done`. 2026-12-28, 07:37 to 07:55 UTC. Run unattended on both Macs; written from the saved results.

## Purpose
How much quieter do always-on and `phone_beside.py` make a clean tone at the same spot?

## Method
`python scripts/home_runs.py <other Mac>`: tones from the other Mac at levels set by one reading at the MacBook;
`always_on.py --no-camera` for 75 s, switched off for part of it, then `phone_beside.py --yes --seconds 20`. The
phone lay where the user's head usually is. main at 44bf4c9, then ecc687a for the last run.

## Results
Quieter at the phone, one run each:

| Tone | Player volume | always-on | phone beside | always-on stalls |
| --- | --- | --- | --- | --- |
| 150 Hz | 46 | 3.0 dB | 10.2 dB | 3 |
| 100 Hz | 27 | 5.8 dB | 10.0 dB | 3 |
| 120 Hz | 60 | -1.2 dB | 11.4 dB | 4 |

- always-on took each tone within 13 s, played about 80% of the time and failed every run on the stalls. macOS
  logged "skipping cycle due to overload" for the app at the times of the three stalls looked up.
- After the bigger sound buffer (ecc687a), 150 Hz: 274 stall entries in 72 s, no tone taken, 0.0 dB. Nothing was
  dropped, the app was not late and macOS logged no overload; blocks arrived in pairs. phone beside: 9.4 dB.
- The by-ear timing replay at 100 Hz passed: no retiming over 30 degrees.
- `mac_profile.py` ran; its two sweeps differed by up to 98%, so it is doubtful.
- A first attempt set the other Mac to volume 1, as other sound counted as the tone's loudness. Fixed.

Later (08:02 UTC, main at 0eda818, which counts only a lasting shift as a stall), 150 Hz at 46:

| always-on | stalls counted | overloads in macOS's log | played | quieter at the phone |
| --- | --- | --- | --- | --- |
| as usual | 3 | 3 | from 24 s on, all of it | 2.7 dB |
| `--big-buffer` | 41, one each 1.5 s | 0 | never | 0.0 dB |

The big buffer stopped the overloads, but the stalls are still miscounted with it on this Mac.

With the new stall check (PR 395, 08:14 to 08:19 UTC), one run each:

| Tone | buffer | stalls counted | overloads | played | quieter at the phone |
| --- | --- | --- | --- | --- | --- |
| 150 Hz | big | 0 | 0 | from 26 s, all of it | 1.4 dB |
| 150 Hz | as usual | 2 | 2, same times | all of it | 1.8 dB |
| 100 Hz | big | 0 | 0 | from 26 s, all of it | 2.0 dB |
| 120 Hz | big | 0 | 0 | from 26 s, all of it | -0.3 dB |

With the big buffer always-on runs without stalls, but stays far from what phone beside gave at the same spot.

## Limits
One run per tone and way. The phone stands in for an ear; nothing was measured or heard at the ears.

## Decision
`adapt`

## Conclusion
Beside the head, phone beside gave 10 to 11 dB on all three tones. always-on gave little, with real stalls. The
stalls counted after the buffer change look like the detector taking paired blocks for stalls.

## Next Step
Fix the stall detector or take back the buffer change, find the cause of the real overloads, and run again.
