# Experiment: steady growth alignment and source-step surrogate

## Status
- `planned`
- Start time: 2026-12-28 19:55 UTC

## Purpose
Check whether the primary-only growth window overlaps the controller hush, then
test a matching source-level step in the bounded offline model.

## Control
Use the saved steady 120 Hz source and fixed speaker path. Compare no step with
a `1.53x` source-amplitude step near simulated 20 seconds.

## Variable
Apply the source step at 20 seconds. This equals the observed phone increase of
`3.694 dB` between off-before and middle windows.

## Primary Metric
Late estimated hum level, phone-proxy change, and guard stop time.

## Stop Condition
Stop after one 48-second simulation per case. Do not tune thresholds.

## Setup
- Offline made-up Mac only. No hardware or audio devices.
- Source: steady 120 Hz, peak `0.0028`.
- Speaker path: accurate fixed path.
- Actual phone windows and controller history from
  `runs/local-secondary-hardware/20261228-194143` and
  `runs/always-on/20261228-194237-084115/report.json`.

## Run Command
Inline Python with `OPENBLAS_NUM_THREADS=1`, using the existing made-up Mac
controller and path model.

## Results
The saved phone windows have usable wall-clock ordering, but controller event
times are not directly aligned. The phone controller start was monotonic
`878132.546`; the phone windows began at relative times `-4.03`, `12.01`, and
`27.01` seconds. The controller report records its hush at app time `15.57 s`,
but it has no matching monotonic timestamp. Therefore the middle phone window's
overlap with the hush cannot be established from the saved fields alone.

The earlier abort note reports both a Mac-microphone rise and a phone-window
rise, but its wording should not be read as proof of simultaneity. The two
measurements are independent, and this note finds no shared event timestamp.

The bounded offline source-step comparison completed both cases. The no-step
control stayed near estimated hum level `0.00281` through 48.9 simulated seconds.
A `1.53x` source step at 20 s raised the estimate to `0.00429`, close to the
expected scaled level, but it did not reach `0.00660` and did not trigger the
guard. No-step and step cases both ran to completion.

## Decision
`repeat` with an aligned dynamic trace. The source step is a useful scale check,
but it does not reproduce the recorded runaway.

## Conclusion
The saved timing fields cannot prove whether the phone middle window overlapped
the controller hush. A fixed 3.69 dB source increase alone raises the simulated
estimate proportionally and remains stable, unlike the observed growth.

## Next Step
Use a trace with a time-varying speaker path or controller command failure and
shared timestamps. Do not infer the real cause from this source-step simulation.
