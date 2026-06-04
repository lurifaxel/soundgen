# Experiment: Predictive 140 Hz gate instability

## Status
- `aborted`
- Start time: 2026-06-04 06:33 UTC
- End time: 2026-06-04 06:33 UTC

## Purpose
Validate the dedicated one-shot `140 Hz` predictive launcher on the current JBL / Mac / Android setup and compare the predictive hold against the frozen-hold baseline.

## Hypothesis
If the launcher can reuse the quiet tone setup and the health diagnostic is stable enough, then the predictive tracker should run end to end and produce a comparable final report.

## Control
Same deterministic prep, same wrapper flow, same `140 Hz` tone, same JBL Flip 5 source, same MacBook Pro anti path.

## Variable
Predictive hold enabled in `scripts/run_phone_quiet_spot_search.py` with the dedicated launcher and the current health-gate logic.

## Primary Metric
Whether the wrapper reaches the predictive hold and produces a final report that can be compared against the frozen-hold baseline.

## Stop Condition
Stop after one bounded validation attempt when the health gate is unstable enough that the predictive tracker cannot be evaluated reliably.

## Setup
- Source: `JBL Flip 5`
- Anti: `MacBook Pro Speakers`
- Signal type: `140 Hz`
- Control path: `scripts/run_phone_predictive_140hz.py`
- Important parameters: fixed `--skip-source-calibration`, health diagnostic injected into the predictive run, quiet tone baseline, bounded search/hold

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_140hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" --source-amplitude 0.12 --diagnostic-anti-amplitude 0.06`

## Procedure
1. Run deterministic prep.
2. Run the quiet health diagnostic.
3. Inject the resulting authority report into the predictive run.
4. Compare the predictive hold against the frozen-hold baseline if the run reaches the tracker.

## Results
The wrapper and health diagnostic wiring are now correct, but the health gate is still unstable enough on this geometry that the predictive run cannot be validated reliably. The same launcher can produce a healthy-looking source path in one pass and then fail the next pass before the tracker starts, so the actual predictive hold is still unproven on the current setup.

Observed issue:
- source visibility and anti visibility fluctuate run-to-run
- the health gate may pass in direct diagnostics but fail in the wrapper run
- the setup is therefore not stable enough to validate the predictive tracker as a bounded one-shot command

## Conclusion
The tracker code path is wired, but the current source/anti health gate is too unstable on this physical setup to support a reliable predictive validation. The current geometry likely needs a different setup state before this goal can be completed.

## Next Step
Treat the predictive tracker branch as blocked until the hardware state or geometry changes enough to make the health gate stable.
