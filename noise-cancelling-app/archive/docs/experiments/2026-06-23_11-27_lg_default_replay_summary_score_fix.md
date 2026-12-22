# Experiment: LG default replay summary score fix

## Status
- `done`
- Start time: 2026-06-23 11:27 UTC
- End time:   2026-06-23 11:27 UTC

## Purpose
Make replay use the quiet-spot summary shape so it can rank LG `default` candidates from saved benchmark artifacts.

## Hypothesis
If replay can synthesize the raw score from the benchmark summary, it can surface a real control-law winner instead of a null selection.

## Control
- Existing LG default replay helper and saved loose-family quiet-spot reports.

## Variable
- Replay candidate scoring from the summary-backed quiet-spot report shape.

## Primary Metric
- `best_control_law_variant.name`

## Stop Condition
- Stop after one replay verification pass and one focused test run.

## Setup
- Device(s): none, offline replay only
- Signal type: saved LG quiet-spot reports and benchmark summaries

## Results
- Replay now produces a ranked control-law winner from the saved summary shape.
- The best variant on the loose family is `update clipping`.
- The selected durability cell is now derived from the actual summary-backed score rather than a null raw-capture path.

## Decision
- `promote`

## Conclusion
The replay selector is usable again and now returns a concrete winner.

## Next Step
Use the selected replay winner as the offline seed for the next LG hardware validation once the source device is available.
