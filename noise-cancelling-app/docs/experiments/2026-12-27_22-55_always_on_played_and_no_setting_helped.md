# Experiment: always-on on the machine hum, anti-tones played

## Status
- `done`. 2026-12-27, 21:46 to 21:51 UTC. Run by the user; read from the saved run.

## Purpose
Repeat [the run that took no hum](2026-12-27_22-40_always_on_took_no_hum.md), with the fix for it.

## Method
`sounds/machine-hum-120Hz.wav` from the other Mac at volume 60. `python scripts/always_on.py`, main at 0d068fd.
Run `runs/always-on/20261227-214634-195403`.

## Results
The user: "Don't think it worked at all, not sure it tried?"

- It took 102 and 120 Hz, the speaker test passed at 27 s, and anti-tones played from about 30 s. 154 Hz joined at
  about 67 s. No stalls or errors.
- It played at half strength, as `y` was never pressed: at most 6 dB even with a perfect guess.
- `n` was pressed five times. The first four moved all the hums together through the four timings, so from about
  224 s every hum was left alone.

## Limits
Nothing was measured at the ears, so whether any timing helped any one hum is not known.

## Decision
`repeat`

## Conclusion
The app did play. By ear, no timing made a clear difference. One `n` judges all the hums at once, so the mixes of
timings are never tried, and half strength makes a difference hard to hear.

## Next Step
Measure this hum at the ears with the phone. Let `y` and `n` judge one hum at a time, or try full strength.
