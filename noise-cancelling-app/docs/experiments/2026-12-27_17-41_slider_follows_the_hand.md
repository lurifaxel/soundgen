# Experiment: the slider that follows the hand at once

## Status
- `done`. 2026-12-27, tone 15:41:14 to 15:42:29 UTC. Run by the user; read from the saved run.

## Purpose
After [the narrow slider](2026-12-27_15-05_narrow_slider_try.md): full range with the likely part marked, sound that
no longer trails the hand by up to 0.8 s, and a start at the likeliest spot. Is the quiet spot found faster?

## Method
150 Hz from the other Mac at volume 60, `quiet.py --by-ear` at 26fe8ec on the main Mac. Run
`runs/user/20261227-154121-798897`.

## Results
The user: "Tone off. That was much better"

| Try | Seconds to both choices | Ended at, against the Mac's own null | Slider moved through |
| --- | --- | --- | --- |
| [first](2026-12-27_14-45_first_slider_try.md), 3 slides | about 160 | +5.0 dB, +46 degrees | not saved |
| [second](2026-12-27_15-05_narrow_slider_try.md), narrow | about 110 | +5.5 dB, +24 degrees | all of the range |
| this one, 2 slides | 22 | +4.9 dB, +39 degrees | 21 to 85% (timing), 34 to 73% (strength) |

- 14 s for timing, 8 s for strength.
- Started at +5.0 dB, +40 degrees, and both choices ended within 1 degree and 0.1 dB of it.
- Turned off and on after. No stalls, errors or safety stops.

## Limits
No microphone at the ears. The start was taken from the same desk and listener's earlier tries, and the choice ended
on it: this shows the start is good here and that it can be confirmed quickly, not that a far-off spot is found fast.

## Decision
`promote`

## Conclusion
With the sound following at once and a good start, the by-ear way takes about 20 s here.

## Next Step
Try it after moving the Mac, where the start is wrong.
