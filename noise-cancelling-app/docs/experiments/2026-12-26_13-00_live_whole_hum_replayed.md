# Live mode on the whole sound: several tones, replayed (simulated)

## Status
- `done`. Made-up desk in made-up time (`noise_cancelling/simulate_live.py`); nothing played or recorded.

## Purpose
[The first live runs](2026-12-26_12-10_live_series_two_macs.md) took a main tone down but little of a whole hum,
and several tones made some louder. What takes the most off the whole sound?

## Method
`python -m noise_cancelling.simulate_live sounds/*.wav`: the real `Live` session and tone player, the recording
at the phone, 0.26 s from command to sound, 0.4 s phone windows. Score: A-weighted level off against on, after 15 s.
Also two made-up hums: `hum_check.demo` (100 and 200 Hz with hiss) and five harmonics of 100 Hz with hiss.
How far ahead each recording can be predicted was checked offline with a throwaway script.

## Results, dB(A) quieter
| Noise | 1 tone, before | 3 tones, before | 5 tones, before | 1 tone | 3 tones | 5 tones |
| --- | --- | --- | --- | --- | --- | --- |
| freezer | 1.8 | -0.9 | -2.3 | 1.8 | 1.8 | 1.8 |
| fridge | -0.5 | -0.9 | -1.3 | -0.5 | -0.5 | -0.5 |
| transformer | 3.5 | 2.0 | 2.0 | 3.5 | 3.5 | 3.5 |
| two-tone hum | | | | 2.7 | 15.9 | 15.9 |
| five-tone hum | | | | 0.4 | 4.8 | 18.1 |

- The replay gives the live series' picture: transformer and freezer gain, fridge does not, more tones hurt.
- A cause of the harm: every correction of any tone counted every tone's old reading again, so with several
  tones the loudest was learned again over and over. Fixed.
- Extra tones are now tried only when steady, and left alone unless they get 6 dB quieter.
- Fridge: with no delay at all, one anti-tone that follows its beating would give 5.3 dB(A), 3.5 with 0.3 s from
  reading to sound, 1 with 0.7 s and nothing with 1.2 s. Linear prediction and fitting close lines did not help
  at the longer delays. The phone loop takes over 1 s, so it was not built.
- Freezer and transformer are within 0.5 dB of what one tone could give with no delay.

## Conclusion
Five tones by default: never worse than one here, and far better on a steady hum. The recorded hums are mostly
wandering sound, so they cannot get much quieter than this with the phone as the only microphone.

## Next step
Rerun the live series with `--hum-tones 5`. For noises with several clear tones, pick or record a steadier hum.
