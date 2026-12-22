# Experiment: Predictive launcher consensus gate validation

## Status
- `done`
- Start time: 2026-06-04 07:48 UTC
- End time: 2026-06-04 07:48 UTC

## Purpose
Verify that the predictive `140 Hz` launcher can run through the health gate with a repeated consensus diagnostic and then execute the tracker on the current JBL / Mac / Android setup.

## Hypothesis
If the health gate uses repeated probe rounds and a consensus rule instead of a single short segment, the launcher should stop flapping and reach the predictive hold.

## Control
Same deterministic prep, same JBL Flip 5 source, same MacBook Pro Speakers anti path, same fixed `140 Hz` source baseline.

## Variable
Multi-sample consensus health diagnostic with repeated source/anti probe rounds and combined RMS/tone/confidence visibility checks.

## Primary Metric
Whether the wrapper reaches the predictive experiment and whether the final predictive hold beats the frozen-hold baseline.

## Setup
- Source: `JBL Flip 5`
- Anti: `MacBook Pro Speakers`
- Signal type: `140 Hz`
- Predictive launcher: `scripts/run_phone_predictive_140hz.py`
- Health diagnostic: repeated probe rounds, `0.12` source amplitude, `0.06` anti amplitude

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_140hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-amplitude 0.12 --diagnostic-anti-amplitude 0.06`

## Procedure
1. Run deterministic prep.
2. Run the consensus health diagnostic.
3. Inject the resulting authority report into the predictive search.
4. Compare the predictive hold against the frozen-hold baseline.

## Results
The new repeated-probe health diagnostic stabilized the launcher well enough to reach the predictive experiment. The health diagnostic no longer flipped on a single pass, and the one-shot predictive run completed end to end.

Final predictive result:
- `ok=false`
- `final_tone_reduction_db=0.035753404421861035`
- `best_tone_reduction_db=0.32276666823115363`

Artifacts:
- Wrapper summary: `runs/phone_predictive_140hz/20260604-074756_phone_experiment_summary.json`
- Predictive report: `runs/phone_predictive_140hz/20260604-074835_phone_quiet_spot_search/report.json`
- Health diagnostic report used by the wrapper: `runs/phone_source_authority/20260604-074709_phone_health_diagnostic/report.json`

## Conclusion
The long-term consensus gate fix worked: it removed the single-pass health flapping and let the predictive launcher run. The predictive tracker still does not beat the frozen-hold baseline on this geometry, so the remaining blocker is algorithmic performance rather than launcher stability.

## Next Step
Tune the predictive update rule itself, or change the geometry, if the goal is to beat frozen hold on the same 140 Hz path.
