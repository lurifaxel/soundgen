# Experiment: phone at a fixed spot as a second reference for both ears (simulated)

## Status
- `done`. Simulation only.
- Start time: 2026-12-25:13-38 UTC
- End time: 2026-12-25:13-50 UTC (note written afterwards)

## Purpose
Use the phone's and the Mac's microphones together (the person's idea).

## Hypothesis
The phone on a shoulder sees the Mac's drift and corrects it for both ears.

## Control
The same room with the Mac microphone alone.

## Variable
Drift (none, 30% at once, over a minute); what is left of the phone's clock rate (0, 0.002, 0.01 rad/s at
100 Hz); pitch 100, 150, 200 Hz, and 400 for comparison; head still or 2 cm off.

## Primary Metric
Median dB quieter at each ear over the second of two minutes, 100 rooms (40 for 400 Hz).

## Stop Condition
No gain under drift.

## Setup
The phone measured at the spot like an ear, 0.5 s delay, 8 readings averaged.

## Run Command
`python -m noise_cancelling.simulate_phone_spot`

## Results
Left / right, head still:

| Case | Mac alone | With phone, clock 0 | clock 0.002 | clock 0.01 |
| --- | --- | --- | --- | --- |
| 100 Hz, 30% at once | 8.5 / 8.1 | 13.3 / 12.5 | 13.2 / 12.4 | 8.2 / 7.9 |
| 100 Hz, no drift | 14.3 / 13.0 | 13.1 / 12.4 | 13.5 / 12.0 | 8.4 / 8.3 |
| 150 Hz, 30% at once | 9.5 / 9.3 | 14.2 / 13.0 | 12.9 / 12.2 | 4.3 / 4.4 |
| 200 Hz, 30% at once | 9.3 / 9.1 | 13.8 / 12.6 | 11.3 / 11.1 | -0.1 / -0.3 |
| 200 Hz, no drift | 15.3 / 14.4 | 14.3 / 13.1 | 11.9 / 11.5 | -0.2 / -0.5 |
| 400 Hz, 30% at once | 6.7 / 7.8 | 8.0 / 9.5 | 4.8 / 6.7 | -4.0 / -4.1 |

The head moved 2 cm gives about the same figures.

## Decision
- `iterate`

## Conclusion
Under drift it wins back 3 to 5 dB at both ears at 100 to 200 Hz, if the phone's clock rate is taken out to
about 0.002 rad/s at 100 Hz; without drift it costs about 1 dB or more. Much worse clocks make it harmful,
so it needs a guard. Whether the real phone's clock can be held that well is not known. Only drift on the
Mac's side was simulated.

## Next Step
Measure what is left of the phone's clock rate in saved runs; then build it with a guard that drops the
phone's correction when it disagrees.
