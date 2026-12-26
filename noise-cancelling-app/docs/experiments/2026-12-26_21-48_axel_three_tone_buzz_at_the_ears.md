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
- **The built-in figures are not to be trusted:** misfit 0.48 and 0.43, where good holds give about 0.05. No warning.
- No stalls; speakers below their limit.

## Limits
No `c` check, so nothing measured on and off at the ears, and no figure per tone.

## Decision
`tune`

## Next Step
Find why two tones fit so badly (replay the holds), warn on a high misfit, let the third tone in, and repeat with `c`.
