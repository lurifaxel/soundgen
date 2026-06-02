# Experiment: algorithm comparison simulation sweep

## Status
- `done`
- Start time: 2026-06-02:06-34-00
- End time: 2026-06-02:06-36-00

## Purpose
Compare the simulation-capable ANC algorithm families already present in the repo before running the best candidates on hardware.

## Hypothesis
At least one of the repo-native or `padasip`-backed adaptive filters will rank clearly better than the others on the existing benchmark scenario sets, and the ranking will be stable enough to justify a smaller hardware subset.

## Control
The current realtime `builtin` controller and the existing benchmark scenario sets in `benchmarks/scenarios/`.

## Variable
Controller family:
- `builtin`
- `nlms`
- `rls`
- `ap`
- `padasip_nlms`
- `padasip_rls`
- `padasip_ap`

## Primary Metric
Mean and worst-case `experience_mic_reduction_db` across the benchmark scenario sets, plus convergence and clipping indicators from `anc_simulation.py`.

## Stop Condition
Stop after the simulation-capable families are ranked and the results are clear enough to choose a hardware subset.

## Setup
- Repo-native simulation entry point: `src/anc_simulation.py`
- Benchmark scenarios: `synthetic_validation`, `phone_placement_validation`, `no_signal`
- Commit hash: current working tree before this run

## Run Command
Run the benchmark scenario evaluation with the existing simulation helper:
`./.venv/bin/python` calling `tests/optimize_sim.evaluate_controller(...)` over `synthetic_validation`, `phone_placement_validation`, and `no_signal`.

## Procedure
1. Evaluate the simulation-capable algorithms on the benchmark scenario sets.
2. Aggregate reduction, convergence, and clipping metrics.
3. Rank the algorithms by the same comparison rule.
4. Record the ranking and the artifact paths in this note.

## Expected Failure Mode
The simulation-capable algorithms do not separate clearly enough to justify a smaller hardware subset, or the hardware-only families need separate treatment because the simulation harness does not cover them directly.

## Artifacts
- `runs/.../simulation_algorithm_comparison.json`
- `runs/.../simulation_algorithm_comparison.txt`

## Results
- The simulation-capable family produced one clear loser: `padasip_rls`.
- `builtin`, `padasip_nlms`, and `padasip_ap` clustered together on the composite score.
- The simulation harness does not meaningfully separate `builtin` from the `padasip_nlms` / `padasip_ap` pair under the current scenario set.
- `padasip_rls` was far worse on the composite score and should not be prioritized from simulation alone.

## Decision
- `proceed`

## Conclusion
The simulation sweep is useful as a coarse filter, but the current harness does not fully discriminate the best of the remaining NLMS/AP-like options.

## Next Step
Use the simulation ranking to inform the hardware comparison notes and the final synthesis.

## Notes
The path-aware tone controller and calibration-seeded quiet-spot SPSA will be evaluated on hardware in a separate comparison bucket because the current simulation harness does not model them like-for-like.
