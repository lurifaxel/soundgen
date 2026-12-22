# Current Understanding: LG default-source hold pulse stabilization

## Snapshot
- Status: `active`
- Last updated: `2026-06-18 14:24 UTC`
- Scope: the LG H870 `default` source, the canonical 180 Hz 10-second hold, and the final-hold pulsing problem

## What We Know
- The canonical LG benchmark is repeatable and still usable as a comparator.
- The previous final hold could pulse clearly at about the segment cadence.
- That pulsing was part of the measured result and part of the listening experience.
- The baseline wrapper now uses a continuous final hold with a separate source-only control window.

## What Seems Non-Viable
- Keeping the old interleaved final-hold shape as the default.
- Treating the pulsing as a harmless reporting artifact.
- Chasing more margin before the hold sounds stable.

## What Still Looks Plausible
- A continuous final-hold path that preserves the current benchmark schema.
- A small hold-profile change that keeps the quiet spot smooth across the full window.
- A follow-up benchmark that checks whether the smoother hold still beats canonical.

## Current Constraint
- The main blocker is final-hold cadence stability, not benchmark plumbing.

## Algorithm Overview
- Run the canonical LG baseline, then compare a candidate hold profile against it with a continuous 10-second final hold and a separate control window.

## Domain Terms
- `default`: the LG H870 mic source that currently behaves most reliably.
- `final-hold`: the 10-second verification window at the end of the LG benchmark.
- `pulsing`: audible on/off anti-noise changes across the hold cadence.

## Most Useful Next Experiments
- Re-run the LG hold-margin benchmark with the continuous final hold.
- Check whether the candidate still clears the canonical comparator without the audible pulse.
- If the pulse remains, adjust only the final-hold transition rule.

## What To Change
- Final-hold transition behavior.
- Keep the LG source fixed at `default`.
- Keep the benchmark report schema intact.

## What Not To Spend Time On
- Source-mode ranking.
- Broad geometry changes before the hold is stable.
- Harness churn that does not affect the final-hold cadence.

## Evidence Links
- [2026-06-18_14-24_lg_default_hold_pulse_stabilization.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-18_14-24_lg_default_hold_pulse_stabilization.md)
- [README.md](/Users/axel/Dev/soundgen/noise-cancelling-app/README.md)
- [scripts/run_lg_default_source_cancellation_baseline.py](/Users/axel/Dev/soundgen/noise-cancelling-app/scripts/run_lg_default_source_cancellation_baseline.py)

## Notes
- The continuous-hold change should be verified with the same LG benchmark before any new margin claim.
