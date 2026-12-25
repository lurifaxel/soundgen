# Experiment: save the speaker-to-ear paths at every pitch

## Status
- `done`. Simulation only. Nothing was built into the app.
- Start time: 2026-12-25:01-00 UTC
- End time: 2026-12-25:01-45 UTC. Written after the runs.

## Purpose
The person's idea: put the phone at each ear once, then handle whatever hum comes. A saved calibration fits
only the pitches it was measured at. Would saving the speaker paths from 80 to 500 Hz remove that limit?

## Hypothesis
A sweep of some seconds at each ear gives the paths at any pitch, and a new hum then gets within 3 dB of
measuring it fresh.

## Control
Rooms of `simulate_ears`, one tone's level at most 0.06, the phone's noise as tonight's ear holds left it
unexplained (about 40 millionths of full scale in a 0.4 s reading), taken as white. A path from a speaker to
an ear of 0.01 per unit, between the ears measured at volume 40.

## Variable
The sweep's length; test tones at several spacings instead; what is known when aiming at a new hum.

## Primary Metric
dB at each ear for a hum never calibrated, against measuring it fresh.

## Run Command
`python -m noise_cancelling.simulate_sweep` (8 minutes).

## Results
```
sweep: error of a path at any pitch, median and worst tenth
  phone noise as seen     2 s an ear:  62.6% 156.9%
  phone noise as seen     5 s an ear:  39.0%  98.7%
  phone noise as seen    10 s an ear:  27.8%  69.1%
  phone noise as seen    20 s an ear:  19.5%  49.6%
  phone noise as seen    60 s an ear:  11.3%  28.4%
  ten times that          2 s an ear: 623.4% 1564.5%
  ten times that          5 s an ear: 393.1% 974.7%
  ten times that         10 s an ear: 277.4% 690.0%
  ten times that         20 s an ear: 196.0% 491.1%
  ten times that         60 s an ear: 113.8% 287.4%
tones apart, no noise: error between them, median and worst tenth
  every  1 Hz (420 tones):   0.6%   1.9%
  every  2 Hz (210 tones):   2.3%   7.4%
  every  5 Hz ( 84 tones):  11.5%  35.7%
  every 10 Hz ( 42 tones):  26.9%  73.7%
a new hum, head moved 2 cm: median dB near/far ear
  100 Hz holds at both ears, fresh   15.5  13.9  louder 0% 0%
  100 Hz one spot, fresh             11.9   8.4  louder 0% 4%
  100 Hz one spot, saved 5% off      12.0   8.0  louder 0% 3%
  100 Hz one spot, saved 20% off     10.8   8.0  louder 0% 4%
  150 Hz holds at both ears, fresh   18.9  20.4  louder 1% 1%
  150 Hz one spot, fresh             14.2   6.7  louder 1% 16%
  150 Hz one spot, saved 5% off      16.0   7.3  louder 1% 15%
  150 Hz one spot, saved 20% off     13.1   6.5  louder 1% 16%
  200 Hz holds at both ears, fresh   18.5  17.2  louder 3% 2%
  200 Hz one spot, fresh             11.3   2.5  louder 6% 32%
  200 Hz one spot, saved 5% off      12.5   2.2  louder 7% 36%
  200 Hz one spot, saved 20% off     11.2   2.0  louder 8% 37%
  300 Hz holds at both ears, fresh   18.8  18.1  louder 3% 2%
  300 Hz one spot, fresh              8.7   0.3  louder 8% 47%
  300 Hz one spot, saved 5% off      12.2   0.7  louder 6% 46%
  300 Hz one spot, saved 20% off     10.9   0.7  louder 7% 46%
```

## Conclusion
Not built: it does not get within 3 dB of fresh, and the sweep is not what stops it.

- Aiming at the ears needs two things: the paths from the speakers to the ears, and the hum itself at the
  ears. Only the first can be saved. A new hum has to be heard near the ears, live.
- Against fresh holds at both ears, saved paths with the phone at one spot are 3 to 9 dB short at the near
  ear at 100 to 300 Hz and 6 to 18 dB short at the far one, even when the paths are only 5% off.
- Against the quick mode (one fresh hold at a spot), saved paths add -1 to 3.5 dB at the near ear and at most
  0.6 dB at the far one. The quick mode needs no saved paths and is already built.
- A hold at each ear for the new hum would give the fresh numbers, and measures the paths on the way, so
  saved paths save seconds there, not holds.

The sweep itself:
- Test tones every 2 Hz give the paths between them within 2% (worst tenth 7%), every 1 Hz within 0.6%.
  Every 5 Hz is already 12% off.
- With the phone's noise, a sweep leaves 28% error after 10 s at each ear and 11% after 60 s. About 5 minutes
  at each ear would give 5%. The noise figure is rough and probably pessimistic: it also holds the speakers'
  own unevenness.
- Saved paths are also tied to the sound system's delay. A later run would have to play a test sound that the
  phone hears, to line them up again, so the phone cannot stay silent even then.

## Decision
- `discard`.

## Next Step
The plan if the goal stays "calibrate rarely, then handle any hum":
1. Use the quick mode (`--quick`) for a new hum. Try it on the Mac after milestone 1.
2. For more than one fixed spot, the thing to build is a phone that stays by the ear and listens live. That
   needs readings from the phone many times a second; first measure how late they arrive.
