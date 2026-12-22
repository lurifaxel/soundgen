# Experiment: LG default quick probe screening update

## Status
- `done`
- Start time: 2026-06-23 17:21 UTC
- End time: 2026-06-23 17:21 UTC

## Purpose
Make the quick offline candidate loop less synthetic-only by including phone-like validation and no-signal safety slices in the screening pass.

## Hypothesis
If quick screening sees phone-like and safety slices early, it will rank candidates that generalize better to the LG hardware loop.

## Control
The previous quick screen that only ranked the synthetic train slice.

## Variable
Quick screening now combines train, phone-validation, and no-signal probe slices before shortlist ranking.

## Primary Metric
Quick-screen candidate ranking quality, measured by the probe summary used to select shortlist candidates.

## Stop Condition
Stop after one code change and one offline verification pass.

## Setup
- Device(s): none, offline only
- Signal type: simulation and replay-backed candidate screening
- Control path: `tests/optimize_sim.py`

## Run Command
`./.venv/bin/python -m pytest tests/test_optimize_sim.py tests/test_anc_benchmarks.py`
`./.venv/bin/python tests/optimize_sim.py --mode quick --screening-limit 1 --grid-limit 2 --top-k 2`

## Results
- The new quick probe helper includes train, phone-validation, and no-signal slices.
- The targeted tests passed.
- The quick optimizer completed successfully with the new probe set.
- The quick run still ranked a synthetic-train-heavy candidate first, but it now evaluated that candidate against phone-like and safety slices before shortlist ranking.

## Decision
- `done`

## Conclusion
The quick offline screen is now less synthetic-only and better aligned with the hardware loop.

## Next Step
Use the updated quick probe path for the next offline candidate iteration.
