# Experiment: LG default live v4 replay search

## Status
- `done`
- Start time: 2026-06-23 20:42 UTC

## Purpose
Replay the strongest live benchmark round to see whether it exposes a better offline candidate than the earlier replay searches.

## Hypothesis
The round-04 live artifact can replay to a stronger candidate than the round-03 and round-05 artifacts.

## Control
The earlier live replay searches.

## Variable
The round-04 live quiet-spot artifact from the strongest absolute hardware round.

## Primary Metric
Replay durability score and centered raw-capture reduction.

## Stop Condition
Stop after one replay pass.

## Results
- The replay pass completed.
- The selected cell had centered raw-capture reduction `3.394 dB`.
- The round-04 artifact was the strongest live replay search so far.

## Conclusion
The round-04 live artifact is the best replay source we have, but it still needs hardware confirmation.
