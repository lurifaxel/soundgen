# Experiment: LG default live v6 replay search

## Status
- `done`
- Start time: 2026-06-23 20:20 UTC

## Purpose
Replay the best live v6 quiet-spot artifact to see whether it exposes a stronger offline cell than the older replay frontier.

## Hypothesis
The live v6 artifact contains a replayable cell that can improve the absolute candidate search.

## Control
The earlier replay-selected trial-04 and replay-check families.

## Variable
The live v6 quiet-spot artifact from the best hardware benchmark round.

## Primary Metric
Replay durability score and centered raw-capture reduction.

## Stop Condition
Stop after one replay pass.

## Results
- The replay pass completed.
- The selected cell had centered raw-capture reduction `4.736 dB`.
- The replay frontier was still not enough to guarantee the hardware target.

## Conclusion
The live v6 artifact was informative, but it did not produce a hardware-worthy replay winner.
