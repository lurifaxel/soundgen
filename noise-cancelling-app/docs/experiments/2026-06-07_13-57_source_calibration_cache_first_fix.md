# Experiment: Source calibration cache-first fix

## Status
- `completed`
- Start time: 2026-06-07 13:57 UTC
- End time: 2026-06-07 13:57 UTC

## Purpose
Stop the interactive wrappers from running the loud source-visibility sweep in-room.

## Hypothesis
If the wrappers reuse cached source-visibility reports first, then the health diagnostic stays deterministic and quick without changing the anti-noise path.

## Control
Same JBL Flip 5 or JBL Flip 6 geometry, phone app, and 180 Hz workflow.

## Variable
Source-visibility calibration now uses cached reports only in the wrapper paths.

## Primary Metric
No live source sweep during wrapper startup.

## Stop Condition
Stop once the wrappers reuse cached source-visibility reports and the tests pass.

## Setup
- Wrappers: `run_phone_experiment.py`, `run_phone_predictive_180hz.py`, and `run_phone_quiet_spot_search.py`
- Source visibility script: `run_phone_source_visibility.py`
- Cached report pointer: `latest_report.json`

## Setup Command
`./.venv/bin/python -m pytest tests/test_run_phone_experiment.py tests/test_phone_predictive_180hz.py tests/test_phone_quiet_spot_search.py`

## Run Command
`./.venv/bin/python -m pytest tests/test_run_phone_experiment.py tests/test_phone_predictive_180hz.py tests/test_phone_quiet_spot_search.py`

## Procedure
1. Read the existing wrapper calibration code.
2. Replace the live source sweep with cache lookup.
3. Keep the anti-noise path unchanged.
4. Verify the cache-only behavior in tests.

## Expected Failure Mode
No cached source-visibility report exists, so the wrappers fall back to the default diagnostic amplitude without sweeping.

## Artifacts
- `scripts/run_phone_experiment.py`
- `scripts/run_phone_predictive_180hz.py`
- `scripts/run_phone_quiet_spot_search.py`
- `scripts/run_phone_source_visibility.py`

## Results
- The wrappers now reuse cached source-visibility reports first.
- The interactive path no longer runs the loud sweep by default.
- Tests passed for the affected wrappers.

## Decision
Keep the source-visibility sweep as a standalone manual script only.

## Conclusion
The source calibration path is now quick and deterministic in the wrappers.

## Next Step
Run the next live hold with the cached source amplitude and keep tuning the anti-noise magnitude separately.
