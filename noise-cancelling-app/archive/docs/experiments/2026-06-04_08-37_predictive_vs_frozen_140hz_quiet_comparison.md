# Experiment: Predictive vs frozen 140 Hz quiet comparison

## Status
- `done`
- Start time: 2026-06-04 08:37 UTC
- End time: 2026-06-04 08:40 UTC

## Purpose
Compare the tuned continuous predictive `140 Hz` hold against the frozen-hold baseline on the quiet `0.06` source setting using the same JBL / Mac / Android calibration state.

## Hypothesis
If the conservative predictive update rule is actually helping, the predictive hold should preserve more tone reduction through the final hold than the frozen baseline on the same quiet path.

## Control
Same deterministic prep, same JBL Flip 5 source, same MacBook Pro Speakers anti path, same quiet `0.06` source baseline, same diagnostic artifact reused for both runs.

## Variable
Predictive hold with locked amplitude and shorter phase horizon versus frozen hold on the same `140 Hz` path.

## Primary Metric
Final tone reduction in the 2-second hold compared directly against the frozen-hold baseline.

## Setup
- Source: `JBL Flip 5`
- Anti: `MacBook Pro Speakers`
- Signal type: `140 Hz`
- Source amplitude: `0.06`
- Predictive launcher: `scripts/run_phone_predictive_140hz.py`
- Frozen baseline: `scripts/run_phone_quiet_spot_search.py` without `--final-hold-predictive-track`
- Diagnostic artifact reused for the baseline:
  - `runs/phone_source_authority/20260604-083056_phone_health_diagnostic/report.json`

## Run Commands
- Predictive:
  - `./.venv/bin/python scripts/run_phone_predictive_140hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-amplitude 0.06 --diagnostic-anti-amplitude 0.018`
- Frozen baseline:
  - `./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --server-url http://127.0.0.1:8765 --output-dir runs/phone_predictive_140hz_baseline --source-frequency-hz 140 --source-amplitude 0.06 --skip-source-calibration --authority-report runs/phone_source_authority/20260604-083056_phone_health_diagnostic/report.json --search-frequencies-hz 140 --search-mode spsa --search-amplitudes 0.07,0.09,0.11 --search-phases-deg 240,250,260,270 --spsa-rounds 2 --baseline-sec 1 --score-sec 1 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1 --final-hold-sec 2 --interleave-control`

## Procedure
1. Run the quiet predictive launcher with conservative tracking enabled.
2. Reuse the successful health diagnostic artifact from the predictive run to launch the frozen baseline from the same calibration state.
3. Compare the final hold reductions directly.

## Results
Predictive:
- `final_tone_reduction_db=1.0255605556014658`
- `final_rms_reduction_db=1.365425590930709`
- `best_tone_reduction_db=5.343305333105377`

Frozen baseline:
- `final_tone_reduction_db=4.319818056734235`
- `final_rms_reduction_db=9.343164404703536`
- `best_tone_reduction_db=5.182363822641356`

Interpretation:
- The predictive tracker found a strong short-lived candidate, but it did not preserve that strength through the final hold.
- The frozen baseline held the same quiet path better on the final metric.
- So the predictive hold did **not** beat the frozen-hold baseline on this geometry.

Artifacts:
- Predictive summary: `runs/phone_predictive_140hz/20260604-083053_phone_experiment_summary.json`
- Predictive report: `runs/phone_predictive_140hz/20260604-083132_phone_quiet_spot_search/report.json`
- Frozen baseline report: `runs/phone_predictive_140hz_baseline/20260604-083723_phone_quiet_spot_search/report.json`

## Conclusion
The tracker is now stable enough to run end to end, but on the current JBL / Mac / Android setup it still does not outperform the frozen hold at quiet `140 Hz`. The remaining problem is the predictive control law itself, not the harness.

## Next Step
Either revisit the predictive update rule with a materially different strategy or change the physical setup if the goal is to beat frozen hold on this path.
