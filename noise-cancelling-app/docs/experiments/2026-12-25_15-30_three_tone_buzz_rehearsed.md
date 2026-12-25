# Experiment: a buzz at 100, 200 and 300 Hz with three tones (simulated)

## Status
- `done`. Made-up room; no sound.
- Start time: 2026-12-25:15-24 UTC
- End time: 2026-12-25:15-30 UTC (note written afterwards)

## Purpose
A buzzing transformer, dimmer or lamp may be the first real noise. Does the next session work with three tones?

## Method
`hum_check.py --wav` on a made-up buzz, then `first_run.py --rehearse --max-tones 3 --listen` in a room with the
three tones, also with the "speakers distort" fault.

## Results
- Hum check: 100, 200 and 300 Hz found, 5 to 10 dB quieter in all; it said a run takes the loudest tone only and
  not how to ask for more. Fixed.
- All three tones are played at the same time, so each ear hold is as short as with one (about 17 s simulated).
- The cap of 0.06 is per tone, so three can add up to 0.18 of full scale. The Mac's volume limit of 40 is as
  before. With distorting speakers the spill test lowered the cap, and the run then stopped.
- The result gave one unweighted figure. It now also says each tone and all of them as ears weigh them. Sound
  outside the tones is not measured.

## Conclusion
Works with three tones in the made-up room. The dB figures there say nothing about a desk.

## Next step
A live run.
