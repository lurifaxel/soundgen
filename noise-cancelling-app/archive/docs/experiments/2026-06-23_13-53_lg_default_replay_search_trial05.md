# Experiment: LG default replay search trial 05

## Status
- `done`
- Start time: 2026-06-23 13:53 UTC
- End time:   2026-06-23 13:53 UTC

## Purpose
Check whether the trial-05 loose family can produce a stronger durable replay seed than trial-04.

## Hypothesis
If trial-05 is better than trial-04, it should rank above it in durability or at least keep replay updates aligned with the raw capture gain.

## Control
The trial-04 replay-selected durable seed.

## Variable
Replay ranking over the trial-05 loose-family telemetry.

## Primary Metric
Replay durability score and selected-cell stability.

## Stop Condition
Stop after one replay selection pass.

## Setup
- Device(s): none, offline only
- Signal type: saved LG `default` hold benchmark reports
- Control path: `scripts/replay_phone_140hz_controller.py`
- Important parameters: summary-backed replay reports, stale-telemetry behavior, and the absolute source-only reduction metric

## Run Command
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/lg_default_hold_margin_sweep/20260618-131759_lg_default_hold_margin_sweep/trial_05_predictive-loose/20260618-134031_lg_default_hold_margin_benchmark/round_01/candidate/20260618-134205_lg_default_source_cancellation_baseline/quiet_spot/20260618-134209_phone_quiet_spot_search --raw-window-sec 0.2 --min-confidence-db 0.25 --min-stability-score 0.25 --complex-gain 0.75 --stale-telemetry-repeat-limit 1 --output-dir runs/tmp_lg_default_replay_search_trial05`

## Results
- Trial-05 selected the same durability cell as trial-04: `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.75`, `stale_telemetry_repeat_limit=1`.
- Trial-05 durability score was `5.395`.
- Trial-05 replayed `0 / 10` updates and mismatched `10 / 10`.
- The raw capture gain was still `2.657 dB` RMS reduction and `4.869 dB` tone reduction.
- Trial-05 did not beat the trial-04 replay frontier.

## Decision
- `done`

## Conclusion
Trial-05 is not a better offline seed than trial-04.

## Next Step
Keep trial-04 as the best current replay-selected family.
