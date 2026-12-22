# Experiment: LG default loose-family replay comparison

## Status
- `ongoing`
- Start time: 2026-06-23 11:17 UTC

## Purpose
Compare the best saved loose predictive LG family against the current replay-selected durable gate.

## Hypothesis
If the loose family is truly stronger, replay should surface a durable cell that preserves the absolute source-only gain instead of collapsing into stale-telemetry fallback.

## Control
- The replay-selected durable gate from the earlier LG default replay durability work.

## Variable
- Compare the loose predictive family rounds and replay durability cells.

## Primary Metric
- Absolute source-only reduction against the baseline control.

## Stop Condition
- Stop after one replay comparison pass for the best loose-family round.

## Setup
- Device(s): none, offline replay only
- Signals: saved LG `default` hold benchmark reports and quiet-spot artifacts
- Important artifacts:
  - `runs/lg_default_hold_margin_sweep/20260618-131759_lg_default_hold_margin_sweep/trial_05_predictive-loose/20260618-134031_lg_default_hold_margin_benchmark/round_01/candidate/20260618-134205_lg_default_source_cancellation_baseline/report.json`
  - `runs/lg_default_hold_margin_sweep/20260618-131759_lg_default_hold_margin_sweep/trial_05_predictive-loose/20260618-134031_lg_default_hold_margin_benchmark/round_01/candidate/20260618-134205_lg_default_source_cancellation_baseline/quiet_spot/20260618-134209_phone_quiet_spot_search/report.json`
  - `runs/lg_default_hold_margin_sweep/20260618-131759_lg_default_hold_margin_sweep/trial_05_predictive-loose/20260618-134031_lg_default_hold_margin_benchmark/round_02/candidate/20260618-134435_lg_default_source_cancellation_baseline/report.json`
  - `runs/lg_default_hold_margin_sweep/20260618-131759_lg_default_hold_margin_sweep/trial_05_predictive-loose/20260618-134031_lg_default_hold_margin_benchmark/round_02/candidate/20260618-134435_lg_default_source_cancellation_baseline/quiet_spot/20260618-134450_phone_quiet_spot_search/report.json`

## Run Command
- `./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir <quiet_spot_report_dir> --phase final_hold_predictive --control-phase final_control_predictive --window-sec 0 --raw-window-sec 0.2 --min-confidence-db 0.25 --min-stability-score 0.0 --complex-gain 0.75`

## Results
- Round 1 is the best absolute source-only loose-family candidate so far.
- Round 1 absolute reduction: `4.033150021772087 dB`.
- Round 1 final-hold reduction mean versus canonical: `2.656969969140931 dB`.
- Round 1 replay with `stale_telemetry_repeat_limit=3` still selected `raw_window_sec=0.1`, `min_confidence_db=0`, `min_stability_score=0`, `complex_gain=0.5625`.
- Round 1 replay with `stale_telemetry_repeat_limit=3` fell back `29 / 39` samples and ended with `freeze_reason = stale_telemetry`.
- Round 2 replay with `stale_telemetry_repeat_limit=3` fell back `33 / 49` samples and also ended with `freeze_reason = stale_telemetry`.
- Round 2 still did not preserve the absolute source-only gain.

## Decision
- Keep the loose family as the best source-only seed, but do not treat the stale-repeat tweak as a durable fix.

## Conclusion
The loose family still owns the best absolute source-only result, but replay keeps collapsing on stale telemetry. The next useful work is to fix that limiter or find a more durable seed.
