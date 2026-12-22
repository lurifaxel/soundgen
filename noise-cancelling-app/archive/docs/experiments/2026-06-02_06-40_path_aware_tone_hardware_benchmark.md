# Experiment: path-aware tone hardware benchmark

## Status
- `done`
- Start time: 2026-06-02:06-40-00
- End time: 2026-06-02:06-50-39

## Purpose
Measure the existing Mac tone controller family on live hardware and compare the baseline, hill-climb, and path-aware variants.

## Hypothesis
The path-aware tone controller will outperform the plain hill-climb and baseline tone runs on the live Mac hardware path, or fail clearly enough to show it is not the best route.

## Control
The existing tone benchmark baseline and hill-climb flow.

## Variable
Tone control variant:
- baseline / no-cancel
- hill-climb
- path-aware

## Primary Metric
`estimated_reduction_db` and the `path_aware_vs_hillclimb_db` comparison from the benchmark summary.

## Stop Condition
Stop after the benchmark completes the configured repeats and the best tone path is clear enough to compare against the other families.

## Setup
- Hardware path: Mac microphone and Mac speakers
- Input device: `MacBook Pro Microphone`
- Output device: `MacBook Pro Speakers`
- Repo entry point: `scripts/run_mac_tone_benchmark.py`
- Commit hash: current working tree before this run

## Run Command
`./.venv/bin/python scripts/run_mac_tone_benchmark.py --input-device 1 --output-device 2 --freq 120 --repeats 3 --output-dir runs/mac_tone_benchmark`

## Procedure
1. Run the tone benchmark across baseline, hill-climb, and path-aware variants.
2. Keep the device pair and frequency fixed across repeats.
3. Record the summary metrics and the benchmark output directory.
4. Use the benchmark result to inform the final comparison note.

## Expected Failure Mode
The path-aware tone controller does not beat the hill-climb baseline, or the benchmark proves the current tone path is stable but not central to the final quiet-spot goal.

## Artifacts
- `runs/mac_tone_benchmark/.../summary.json`
- `runs/mac_tone_benchmark/.../report.json`

## Results
- Three benchmark repeats completed on the Mac mic/speaker path at `120 Hz`.
- `path_aware` beat `hillclimb` on every repeat, but both were still amplification rather than cancellation.
- Mean `path_aware_vs_hillclimb_db` was about `+1.07 dB`, which is better than hill-climb but still not a valid quiet spot.
- `passes_target=false` and `path_aware_safe=false`.

## Decision
- `proceed`

## Conclusion
The path-aware tone controller is the best of the three tone variants here, but the tone benchmark still does not deliver cancellation. It is a useful negative/diagnostic branch, not the path to the current quiet-spot target.

## Next Step
Use the tone benchmark as context only; the main comparison should focus on the quieter-spot SPSA and the simulation/hardware realtime families.

## Notes
This benchmark does not cover the quiet-spot SPSA family; that family has its own hardware runs and will be summarized separately.
