# Experiment: reuse the measured speaker path to lock faster

## Status
- `done`
- Start time: 2026-12-22:20-30-00
- End time:   2026-12-22:20-51-00

## Purpose
Cancel a new tone without probing it first.

## Hypothesis
If the anti speaker's path to the phone is measured once on a grid of frequencies and interpolated, the time from a new noise to every tone 15 dB down will fall from 7 to 10 s to under 5 s.

## Control
The probe mode (`--mode probe`, the default), same devices and placement.

## Variable
`--mode reuse`.

## Primary Metric
Seconds to every tone 15 dB down, cold start and tones added while running.

## Stop Condition
Drop the mode if it reduces less than probe mode after holding.

## Setup
MacBook Pro, Pixel 10, "Huset JBL Flip 6"; nothing moved.

## Results
Final version, seconds to every tone 15 dB down:

| Case | probe | reuse |
|---|---|---|
| Two tones, cold start | 7.0 | 6.1 |
| Two new tones replacing them | 7.6 and 8.5 | 6.5 and 6.5 |
| Hum, cold start | 7.2 | 6.6 |
| Hum after holding 30 s, 50 to 2000 Hz | 25.5 dB | 28.8 dB |
| Extra time before the first noise | none | about 35 s of path measurement |

One run per cell, so differences of a second or so are not firm.

Earlier versions of `reuse` locked in 5.1 to 11.1 s. The stored path is only approximate (first attempts often did nothing: up to about 60 degrees and 2 times off), so the controller now re-solves from what the first attempt did. The measured clock drift varied between -2.5 and -10.4 ppm across calibrations, which is one likely source of the phase error. The fit score of 0.45 reflects extra delay at low frequencies, which the interpolation follows.

Artifacts: `runs/quiet/20261222-{203957,204054}*/report.json` and the later runs of the same date.

## Decision
- `tune`

## Conclusion
The hypothesis (under 5 s) failed. Reuse saves about 1 s and needs no loud test tone, at the cost of the measurement at the start and of nothing being allowed to move. Both modes stay; `probe` is the default.

## Next Step
The remaining time is listening (about 3 s) and about 1 s per command before it shows in a reading. Listen from the running reading stream instead of a separate recording, and measure the clock drift more accurately.
