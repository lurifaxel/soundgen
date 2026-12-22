# Experiment: LG default hold-margin benchmark candidate r1 conf3 stab0

## Status
- `failed`
- Start time: 2026-06-23 13:27 UTC

## Purpose
Validate the replay-selected LG `default` candidate on hardware with a bounded five-round benchmark.

## Hypothesis
If the replay-selected cell is durable, it should preserve positive absolute source-only quieting on hardware.

## Control
Canonical LG hold benchmark with the same source and anti-noise pair.

## Variable
Replay-selected candidate settings from `runs/tmp_replay_check_lg_default_loose_r1_v9/replay_report.json`.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop immediately if the source device is not visible, the prep fails, or the benchmark cannot start.

## Setup
- Device(s): LG H870 phone, MacBook Pro Speakers anti-noise, JBL Flip 5 source expected
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `http://127.0.0.1:8765` with `adb reverse`
- Important parameters: replay-selected `min_confidence_db=3.0`, `min_stability_score=0.0`, `complex_gain=0.75`, `raw_window_sec=0.2`
- Source settings: JBL Flip 5 visible and connected
- Anti-noise settings: MacBook Pro Speakers at volume `100` during prep, benchmark default `70`

## Run Command
`./.venv/bin/python scripts/run_lg_default_hold_margin_benchmark.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --repeats 5 --candidate-final-hold-relock-rounds 1 --candidate-final-hold-lock-amplitude-step 0.0025 --candidate-final-hold-lock-phase-step-deg 2.0 --candidate-final-hold-predictive-track --candidate-final-hold-predictive-horizon-sec 0.2 --candidate-final-hold-predictive-amplitude-step 0.004 --candidate-final-hold-predictive-min-confidence-db 3.0 --candidate-final-hold-predictive-min-stability-score 0.0 --candidate-final-hold-predictive-complex-gain 0.75 --candidate-final-hold-anti-floor 0.018 --output-dir runs/tmp_lg_default_hold_margin_benchmark_candidate_r1_conf3_stab0`

## Procedure
1. Prep the Mac and phone testbed.
2. Run the replay-selected five-round benchmark.
3. Compare candidate and canonical final-hold reduction means.

## Expected Failure Mode
The source device is visible, but the candidate still fails the absolute quieting target.

## Artifacts
- `runs/tmp_lg_default_hold_margin_benchmark_candidate_r1_conf3_stab0/20260623-132737_lg_default_hold_margin_benchmark/summary.json`
- `runs/tmp_replay_check_lg_default_loose_r1_v9/replay_report.json`

## Results
- Prep succeeded and the phone heartbeat was healthy.
- The benchmark ran all five rounds.
- Candidate mean final-hold reduction was `-0.242 dB`.
- Canonical mean final-hold reduction was `-2.685 dB`.
- Candidate beat canonical by `2.443 dB`, which is above the canonical guardrail.
- Candidate mean absolute source-only reduction was `-0.474 dB`.
- No candidate round produced a positive final-hold reduction.
- `JBL Flip 5` was connected before the benchmark started.

## Decision
- `failed`

## Conclusion
The replay-selected candidate is better than canonical, but it still does not deliver real absolute quieting on hardware.

## Next Step
Search offline for a seed that improves absolute source-only reduction, then validate once on hardware.

## Notes
The strongest result here is relative, not absolute.
