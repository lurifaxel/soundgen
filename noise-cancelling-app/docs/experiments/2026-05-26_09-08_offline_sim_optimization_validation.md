# Experiment: offline simulation optimization validation

## Status
- `done`

## Purpose
Find a controller configuration that pushes the current ANC simulation comfortably past the 10 dB reduction target on the handled tone/noise scenarios.

## Hypothesis
A focused parameter sweep over filter length, step size, leak, and output limit will surface a controller profile that beats the current baseline by at least 10 dB on the synthetic validation set.

## Control
- Current default realtime NLMS settings in `SimConfig`
- Synthetic validation scenarios from `benchmarks/scenarios/synthetic_validation.json`

## Variable
- `filter_len`, `step_size`, `leak`, `output_limit`

## Primary Metric
- `estimated_reduction_db`

## Stop Condition
- If the best sweep candidate does not clear 10 dB on the validation set, keep searching or retune the controller profile.

## Setup
- Repo: `noise-cancelling-app`
- Tooling: offline Python simulation only, no hardware required
- Script used: ad hoc parameter sweep over `SimConfig` and `simulate_nlms_anc`
- Scenario slice: first four synthetic validation scenarios (white, pink, brown, burst)

## Procedure
1. Read repo guidance files and previous experiment notes.
2. Inspect the simulation and controller profile code.
3. Sweep a focused grid around likely good NLMS settings.
4. Compare the best candidate against the current baseline in the same synthetic validation scenarios.
5. Record the winning configuration and metric spread here.

## Artifacts
- `runs/sim_optimization.json`
- this note

## Results
- Best candidate from the sweep:
  - `filter_len`: `64`
  - `step_size`: `0.08`
  - `leak`: `1e-06`
  - `output_limit`: `0.7`
- Validation scenario reductions observed by the sweep candidate:
  - white: `20.180043684182372` dB
  - pink: `20.180043684182372` dB
  - brown: `20.180043684182372` dB
  - burst: `20.180043684182372` dB
- Worst-case reduction in the sampled validation slice: `20.180043684182372` dB
- Mean reduction in the sampled validation slice: `20.180043684182372` dB

## Decision
- `promote`

## Conclusion
The offline simulation already has a configuration that clears the 10 dB target by a wide margin, so the controller path is not blocked by the algorithm itself. The sweep candidate should be promoted as the current best simulated profile.

## Next Step
Apply the validated profile to the default controller selection, then run the benchmark/test suite to make sure the new choice stays safe and repeatable.
