# Experiment: LG default replay durability benchmark trial 04

## Status
- `failed`
- Start time: 2026-06-23 13:42 UTC

## Purpose
Validate the replay-selected durable trial-04 LG `default` seed on hardware with a bounded five-round benchmark.

## Hypothesis
If the replay-selected trial-04 seed is actually durable, it should preserve positive absolute source-only quieting on hardware better than the earlier live seed.

## Control
Canonical LG hold benchmark with the same source and anti-noise pair.

## Variable
Replay-selected durable settings from `runs/tmp_lg_default_replay_search_trial04/replay_report.json`.

## Primary Metric
Five-round mean `baseline_minus_candidate_final_hold_reduction_db`.

## Stop Condition
Stop immediately if the source device is not visible, the prep fails, or the benchmark cannot start.

## Setup
- Device(s): LG H870 phone, MacBook Pro Speakers anti-noise, JBL Flip 5 source visible and connected
- Signal type: LG `default` 180 Hz hold benchmark
- Control path: `http://127.0.0.1:8765` with `adb reverse`
- Important parameters: replay-selected `min_confidence_db=0.25`, `min_stability_score=0.25`, `complex_gain=0.75`, `raw_window_sec=0.2`
- Anti-noise settings: MacBook Pro Speakers at volume `100` during prep, benchmark default `70`

## Run Command
`./.venv/bin/python scripts/run_lg_default_replay_durability_benchmark.py --replay-report runs/tmp_lg_default_replay_search_trial04/replay_report.json --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --output-dir runs/tmp_lg_default_replay_search_trial04_benchmark`

## Procedure
1. Prep the Mac and phone testbed.
2. Run the replay-selected five-round benchmark.
3. Compare candidate and canonical final-hold reduction means.

## Expected Failure Mode
The candidate improves over canonical but still misses the absolute source-only target.

## Artifacts
- `runs/tmp_lg_default_replay_search_trial04/replay_report.json`
- `runs/tmp_lg_default_replay_search_trial04_benchmark/20260623-134241_lg_default_hold_margin_benchmark/summary.json`

## Results
- Prep succeeded and the phone heartbeat was healthy.
- The benchmark ran all five rounds.
- Candidate mean final-hold reduction was `0.721 dB`.
- Canonical mean final-hold reduction was `0.195 dB`.
- Candidate beat canonical by `0.527 dB`, which clears the canonical guardrail.
- Candidate mean absolute source-only reduction was `-4.309 dB`.
- At least `4 / 5` rounds were positive versus source-only baseline.
- The result is better than canonical, but it still misses the absolute target.

## Decision
- `failed`

## Conclusion
The replay-selected trial-04 seed is the best live result so far, but it still does not produce real absolute quieting on hardware.

## Next Step
Search offline for a seed that improves absolute source-only reduction, then validate once on hardware.

## Notes
This run is a meaningful improvement over the earlier live seed, but it still misses the objective.
