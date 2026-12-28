# Experiment: late glide window against controller logs

## Status
- `done`. Started 2026-12-28 13:37 UTC.

## Purpose
Explain the late loss in the freshly calibrated 40-volume glide comparison.

## Hypothesis
The controller's pitch or command changes, or the second tone, coincide with the loss.

## Control
The matched steady run in the same setup.

## Primary Metric
Phone-window reduction alongside controller pitch error and command changes.

## Stop Condition
Inspect the saved windows and reports once. Stop if alignment cannot be established.

## Setup
Offline only. Inputs are listed in [the comparison](2026-12-28_13-32_optional_recalibrated_steady_and_glide.md).
Commit 75a3a51 when analysis began. The checkout advanced to 81f14b6 during analysis.

## Run Command
`./.venv/bin/python -m noise_cancelling.analyze_glide_windows`

## Artifacts
Saved phone windows and controller reports from the comparison.

## Results
| Window | Steady drop | Glide drop | Glide controller Hz |
| --- | --- | --- | --- |
| 12 to 16 s | 6.87 dB | 6.75 dB | 120.066 to 120.073 |
| 27 to 31 s | 7.27 dB | 7.39 dB | 120.118 |
| 42 to 46 s | 7.30 dB | 2.78 dB | 120.155 to 120.181 |

- Late steady command magnitude was 0.0547 to 0.0552. Late glide was 0.0374 to 0.0512.
- The glide estimated level reached 0.00176 at 41.216 s, then rose to 0.00241 at 45.099 s.
- Command magnitude and estimated level correlated at 1.000 across four updates.
- The last glide update before the speaker test was 24.960 s. The test ended at 38.613 s, and the next update was 39.893 s.
- The steady test ran from the last update at 23.467 s to completion at 37.120 s. Its next update was 38.443 s.
- The glide phone peak was 120.154 Hz late. It describes the residual, so it cannot establish the source frequency by itself.
- Both runs tested 93 Hz during the middle window and had it active throughout the late window.
- Its late estimated level was 0.00013 to 0.00016 in the glide and 0.00013 to 0.00020 in the steady run.

The controller's command follows its estimated hum level. The glide estimate was lowest near the start of the late window.
The data cannot show whether estimation error, actual source variation, or phase mismatch caused the fall.
## Decision
`repeat` with synchronized source and controller timing if the loss persists.

## Conclusion
The late glide loses 4.52 dB relative to its middle window while the estimated level and command shrink.
The 93 Hz tone also appears in the steady control, which retained its reduction. Its causal role remains unproven.

Phone capture times are approximate. Controller updates pause during speaker tests, leaving one logged update in each middle window.
The phone and Mac clocks lack sample synchronization. Logged commands combine the speaker commands using the estimated split.
Log the estimated hum, residual and played command together during a repeat. Check whether the estimated level shrinks before the phone drop.
