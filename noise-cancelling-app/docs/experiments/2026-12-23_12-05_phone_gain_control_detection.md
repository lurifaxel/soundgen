# Experiment: can a hold show that the phone adjusts its microphone gain?

## Status
- `done`, in simulation only.
- Date: 2026-12-23.

## Purpose
A phone that levels its microphone during an ear hold mis-aims the anti-tones
([independent check](2026-12-23_11-15_runaway_fix_check.md)). Can the hold's own readings show it?

## Method
`simulate_calibration.run` with `Trial(phone_agc=share)`: each phone reading is scaled by
(level / noise level) ** -share. `levelling` is read from each call of `measure_ear`, over 100, 200
and 300 Hz, 30 rooms each (`np.random.default_rng([1, room])`), two holds per room. A hold is
flagged above `MAX_LEVELLING` (0.4). `mic_noise` is reading noise as a share of the tone, `probe`
the test tone as a share of the noise. All other settings are the defaults.

## Results

Holds flagged, by the share of each level change the phone undoes:

| `mic_noise`, `probe` | 0 | 0.3 | 0.5 | 0.7 |
| --- | --- | --- | --- | --- |
| 0.01, 1.0 | 1% | 4% | 79% | 95% |
| 0.01, 0.3 | 4% | 14% | 68% | 88% |
| 0.05, 1.0 | 4% | 13% | 44% | 69% |
| 0.05, 0.3 | 11% | 22% | 37% | 47% |

With quiet readings the estimate's median matches the share put in (0.28, 0.47, 0.66). In the noisy
rows the unsteady-reading check (`MAX_MISFIT`) also flags 36 to 94% of holds.

A first try, the plain disagreement between the two sets of test tones, was dropped: it also
flagged bumped and noisy readings, which then could not be kept.

## Decision
- `promote`.

## Conclusion
Good for a strong gain control with quiet readings. Weak with noisy readings and weak test tones.

## Next Step
On hardware, check that the phone's level holds steady on `voice_recognition`.
