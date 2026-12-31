# Experiment: a before/after preview in the hum hunter (simulated)

## Status
- `done`. In a cloud container, 2026-12-31, about 15:30 to 15:45 UTC. Nothing was played or recorded on hardware.

## Purpose
axel's ears disagreed with the simulated scores, so the hunter now lets them hear a saved spot with and without ear
mode (`noise_cancelling/hunt/preview.py`): 10 s of `simulate_live_ears`, 30 s of cancelling, one ear (the one whose
main tone gains less), tones under 88 Hz left alone. Both clips are turned up alike.

## Method
`preview` and `simulate_live_ears.run` on public and made recordings (the first 10 s; `run` also on the whole of
them), and the page in Chromium with a recording as its microphone: save a spot, ask for the preview, switch sides.
Tests: `test_hum_hunter`, `test_simulate_live_ears`, `test_predict_ears`, `test_phone_follow`.

## Results
| Recording | Preview: main tone, whole sound | Time to make |
| --- | --- | --- |
| freesound 885722, extractor fan, 120 Hz | 14 dB fainter, 2.2 dB(A) quieter | 7.5 s |
| `sounds/buzz-pump-100Hz.wav` (made) | 18 dB fainter, 0.4 dB(A) | 1 s |
| freesound 491751, bathroom fan, 100 Hz | 0.2 dB louder, 0.0 dB(A) | 5 s |
| `sounds/fridge-hum-195Hz.wav` | 0.2 dB louder, 0.0 dB(A) | 5 s |

The page saved a spot and played both sides without script errors.

## Limits
Made-up desk, head still, speakers that reach every level and pitch above 88 Hz. Not heard by anyone yet, and not
tried on an Android phone. The made-up desk stops itself on longer runs of 491751 and 885722.

## Decision
- `keep`.

## Conclusion
The preview shows a clear change only where a hum holds steady.

## Next Step
axel tries it on the phone, with headphones, on a spot with a steady hum.
