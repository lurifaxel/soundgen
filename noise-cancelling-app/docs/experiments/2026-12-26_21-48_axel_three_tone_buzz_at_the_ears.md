# Experiment: a three-tone buzz at axel's ears

## Status
- `done`. 2026-12-26, axel at the main Mac. Read from the saved logs afterwards.

## Purpose
Does the whole of a mains-like buzz (150, 300 and 450 Hz) drop at the ears? Simulation said about 20 dB.

## Method
`live_cancel.py --ears`, main at 182e5c8, Mac volume 70, `buzz-150Hz.wav` from the other MacBook at volume 60.
Runs `runs/live-ears/20261226-214737-410619` and `-214842-569366`.

## Results
- `214737` started before the buzz was on. axel moved to the phone spot, where live mode found all three tones and
  estimated (median) 31 dB at 150 Hz, 25 dB at 300 Hz and 11 dB at 450 Hz. Not at the ears, not on/off.
- `214842`, at the ears: calibrated in 33 s. **Only 150 and 300 Hz were taken**; 450 Hz was more than 20 dB under the
  strongest at the Mac, ear mode's floor. Built-in left 18.8, right 26.5 dB for the two tones together.
- Misfit was 0.48 and 0.43, where good holds give about 0.05, and nothing warned. **Cause unknown:** the raw holds
  came from the phone's stream and were not saved, so they cannot be replayed.
- The built-in check is a real on/off reading at the ear (one each), and holds up per tone:

| Ear | 150 Hz off, on (1e-6) | quieter | 300 Hz off, on | quieter |
| --- | --- | --- | --- | --- |
| Left | 158, 18 | 19 dB | 56, 7.4 | 18 dB |
| Right | 124, 5.2 | 28 dB | 56, 3.8 | 23 dB |

- At the phone spot the buzz was 7 dB louder (A-weighted; 6 dB unweighted) than the evening's 150 Hz tone: 249, 51
  and 30 at 150, 300 and 450 Hz against about 125 for the tone. `afplay -v` is linear, so buzz volume 26 matches the
  tone at 60.
- axel: "Not fantastic, it was all a bit louder than we typically do. The noise cancelling did make the noise quieter,
  but the anti-tones were quite obvious as well (otherwise the anti-tones kind of are inaudible to me)."
- No stalls; speakers below their limit.

## Limits
No `c` check: one on and one off reading per ear. Nothing at 450 Hz at the ears.

## Decision
`tune`

## Next Step
Save the raw holds, warn on a high misfit, let the third tone in, and repeat at buzz volume 26 with `c`. The speaker
map should tell whether the speakers add harmonics; these logs cannot.
