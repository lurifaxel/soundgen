# Experiment: the phone for hums, by the freezer or transformer and on the shoulder (simulated)

## Status
- `done`. Offline; nothing played or recorded. 2026-12-26, about 21:44 to 21:55 UTC (note written after the runs).

## Purpose
axel asked to explore both places for the phone: by the noise and near the listener. The
[fridge by the noise](2026-12-26_22-00_phone_by_the_fridge_as_a_head_start.md) was already done. Left: whether a
cleaner reference helps the two steadier hums, and what the shoulder phone gains at the drift actually measured.

## Stop condition
Less than 1 dB gained in the ordinary case: build nothing.

## By the noise: method
Throwaway variant of `simulate_delay` on `sounds/originals/` (freezer, transformer), the 1 or 5 strongest tones,
scored on the hum alone over the part after 30 s. Mac microphone: 0.26 s from reading to sound, room noise (pink)
none, 10 dB under or as loud as the hum, and a phase and level error from hearing its own speakers of 0, 0.1 or
0.2 rad, wandering over 2 s. Phone: 0.36 or 0.6 s (assumed, not measured), room noise 20 dB lower than at the Mac,
clock 0.001 rad/s off and set right every 30 s. Window and held/predicted: the best of each, for both.

## By the noise: results
dB(A) quieter; the Mac microphone at 0 / 0.1 / 0.2 rad error, the phone at 0.36 s.

| Hum, tones | Room noise | Mac microphone | Phone |
| --- | --- | --- | --- |
| freezer, 5 | none | 3.3 / 3.2 / 2.9 | 3.3 |
| freezer, 5 | as loud | 3.2 / 3.1 / 2.8 | 3.3 |
| transformer, 5 | none | 4.8 / 4.6 / 4.1 | 4.7 |
| transformer, 5 | as loud | 4.3 / 4.1 / 3.6 | 4.7 |

One tone gave the same picture, 2.1 to 3.3 dB. The phone gains 0 to 0.6 dB, the latter only with a 0.2 rad error;
1.1 dB at the transformer with that error and a room as loud as the hum.

## On the shoulder: method
`simulate_phone_spot.run_room` (the app's own `PhoneSpot` rules), 40 rooms, clock 0.001 rad/s, with a 10% level
drift added: the measured median was 8 to 10% over 1 to 10 minutes
([drift](2026-12-25_14-20_drift_is_mostly_level.md)), where the earlier study assumed 30%.

## On the shoulder: results
Median dB quieter at the ears, second minute.

| Hz | Drift | Mac alone | With the phone |
| --- | --- | --- | --- |
| 100 | none | 14.1 | 14.4 |
| 100 | 10% | 13.2 | 14.4 |
| 100 | 30% | 8.4 | 13.1 |
| 200 | none | 14.8 | 14.6 |
| 200 | 10% | 14.0 | 14.4 |
| 200 | 30% | 9.1 | 10.5 |

## Limits
One recording per hum, perfect speakers and aim by the noise. The clock was measured with the Android app over
USB, not the Wi-Fi web page. The shoulder runs drift in level only, which is what `PhoneSpot` corrects.

## Decision
`discard` for new work. Nothing added to live or ear mode. `--phone-spot` stays as it is, off by default.

## Conclusion
By the noise the phone is not worth it: it matters only if the Mac hears the hum badly, and then about 1 dB. On
the shoulder it is worth about 1 dB at 100 Hz and under 0.5 dB at 200 Hz at the usual drift, and 1.5 to 5 dB only
when the drift is large.

## Next step
None unless a real run loses its quiet through drift. Then, with the phone on USB:
`python3 scripts/live_run.py --listen --phone-spot`.
