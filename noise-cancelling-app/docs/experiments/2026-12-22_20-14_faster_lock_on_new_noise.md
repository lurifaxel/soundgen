# Experiment: lock onto a new noise faster

## Status
- `done`
- Start time: 2026-12-22:20-14-00
- End time:   2026-12-22:20-24-00

## Purpose
Shorten the time from a new noise starting to it being cancelled.

## Hypothesis
If the phone sends 0.4 s readings ten times a second and the controller waits only after its own commands, the time until every tone is 15 dB down will fall from about 33 s to under 10 s, because waiting for readings dominates.

## Control
Same devices, placement, hum recording at peak 0.07.

## Variable
Reading window and rate, loop waits, listening time.

## Primary Metric
Seconds from the start of listening until every found tone is at least 15 dB down (phone readings).

## Stop Condition
Stop if reduction in raw audio falls below 20 dB over 50 to 2000 Hz.

## Setup
- MacBook Pro, Pixel 10, "Huset JBL Flip 6"; nothing moved
- Before: listening 13 s (3 s pause, 8 s recording, upload) plus about 20 s solving (`20261222-193856`)
- Before: a new reading every 0.8 s (p90 1.04), a tone fully in a reading after 1.3 to 2.7 s

## Run Command
`./.venv/bin/python scripts/run_quiet.py --source-wav hum.wav --source-peak 0.07 --max-anti-amplitude 0.2`

## Results
| Measure | Before | After |
|---|---|---|
| New reading from the phone | every 0.8 s | every 0.17 s |
| Cold start on the hum, to every tone 15 dB down | about 33 s | 12, then 9 s |
| Cold start, two tones | | 7 s, two runs |
| New tones while running, to 15 dB down | 30 s listening gap plus about 20 s | 7, 7, 7 and 10 s |
| Hum after holding, 50 to 2000 Hz | 28 dB | 27.7 dB |
| Quiet room | silent | silent |

Steps on the way (`run_quiet.py --replace` with two new tones): 20 s with shared timing, 13 to 14 s with per-tone timing, 7 to 10 s after listening faster, 6 baseline readings and not restarting the baseline on one unsteady reading. The first of these also mistook its own fading anti-tones for new tones.

A mid-run level change on the hum recovered in about 7 s.

The held anti-tone, with corrections stopped, now decays faster: 17 dB at the second on recording against about 25 before. The frequency is trimmed from a shorter baseline. While corrections run this does not show.

One run each for most variants, so the times are indicative.

Artifacts: `runs/quiet/20261222-{201556,201731,201846,202313,202333}/report.json` and the two repeat runs between them.

## Decision
- `promote`

## Conclusion
Waiting for readings dominated, as expected. New noise is now cancelled within about 10 s.

## Next Step
Getting well under 5 s needs the speaker path calibrated once and reused, so no probe or long baseline is needed for a new tone.
