# Experiment: LG default live v5 replay search

## Status
- `done`
- Start time: 2026-06-23 20:35 UTC

## Purpose
Replay the strongest live benchmark round to see whether it exposes a better offline candidate than the earlier live-v6 replay search.

## Hypothesis
The strongest live round-05 artifact can produce a replay cell with a better absolute signal than the earlier round-03 artifact.

## Control
The earlier live-v6 replay search artifact.

## Variable
The round-05 live quiet-spot artifact from the best absolute hardware round.

## Primary Metric
Replay durability score and centered raw-capture reduction.

## Stop Condition
Stop after one replay pass.

## Results
- The replay pass completed.
- The selected cell had centered raw-capture reduction `-12.385 dB`.
- The round-05 artifact was worse than the earlier live replay searches.

## Conclusion
The round-05 live artifact does not help the current search.
