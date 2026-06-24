# Experiment: LG 180 Hz quick saturation-cap screen

## Status
- `done`
- Start time: 2026-06-24 11:25 UTC

## Purpose
Keep quick shortlist selection away from aggressively saturating candidates.

## Hypothesis
If quick mode prefers passing candidates under a modest saturation cap, the selected offline winner will be more hardware plausible.

## Control
The previous quick shortlist, which could promote a high-saturation candidate if it passed the quick gate.

## Variable
Add a low-saturation cap before fallback in quick shortlist selection.

## Primary Metric
Selected candidate saturation and offline source-only quality.

## Stop Condition
Stop after one code change and one focused test run, plus one quick optimizer pass.

## Setup
- Device(s): Mac simulation only
- Signal type: LG `default` source profile
- Control path: `tests/optimize_sim.py`
- Important parameters: quick shortlist saturation cap
- Source settings: no live source playback
- Anti-noise settings: no live anti-noise playback
- Commit hash: current worktree
- Hardware check: not required for this pass

## Run Command
`./.venv/bin/python tests/optimize_sim.py --mode quick`

## Results
- The focused test suite passed.
- The quick optimizer selected a less saturating candidate with strong offline source-only improvement.
- Best candidate: `filter_len=112`, `step_size=0.0225`, `leak=1e-06`, `output_limit=0.9`.
- Worst-case saturation fell to `0.04034375`.

## Conclusion
- The quick shortlist is now closer to a hardware-credible basin.

