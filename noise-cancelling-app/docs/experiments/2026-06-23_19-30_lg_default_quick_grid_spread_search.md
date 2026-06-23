# Experiment: LG default quick grid spread search

## Status
- `done`
- Start time: 2026-06-23 19:30 UTC

## Purpose
Make quick simulation screening cover the candidate grid more evenly instead of taking only the first Cartesian products.

## Hypothesis
If quick search samples the grid broadly, it will find stronger offline candidates faster and reduce wasted hardware loops.

## Control
The current quick mode that takes the first few grid entries in lexicographic order.

## Variable
Quick candidate ordering will use spread sampling across the full grid.

## Primary Metric
Best quick-screen candidate quality, measured by the quick shortlist summary and whether it still fits the hardware gate.

## Stop Condition
Stop after one code change and one offline verification pass.

## Results
- Quick mode now samples the grid broadly instead of taking the prefix.
- Quick mode now fully evaluates the shortlist before choosing the best candidate.
- The targeted tests passed.
- The bounded quick run produced a candidate that passed the offline gate.

## Conclusion
The quick offline loop is now useful for selecting a hardware-worthy candidate.
