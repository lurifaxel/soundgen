# Experiment: LG 180 Hz hardware-calibrated final-hold gate backtest

## Status
- `done`
- Start time: 2026-06-24 13:11 UTC
- End time: 2026-06-24 13:11 UTC

## Purpose
Backtest the recent LG `180 Hz` promotion artifacts against the stable `48-tap` canonical baseline using saved summaries only.

## Hypothesis
If the offline gate is calibrated to hardware outcomes, it should reject the recent promoted candidates before another smoke.

## Control
The stable `48-tap` canonical baseline from the LG default benchmark.

## Variable
Evaluate the `128-tap`, `96-tap`, and `112-tap` promotion artifacts from saved summaries only.

## Primary Metric
Candidate mean final-hold reduction versus canonical, source-only positive round count, and baseline-minus-candidate final-hold reduction.

## Setup
- Data sources: saved benchmark summaries under `runs/lg_180hz_profile_promotion_benchmark*`
- Hardware check: not run

## Results
- `128-tap`: candidate mean final-hold reduction `-13.84824997887543 dB`, canonical `-13.336026663591007 dB`, delta `-0.5122233152844231 dB`
- `128-tap`: `0` positive candidate rounds, baseline-minus-candidate final-hold reduction `-24.56824285096696 dB`, `passes_benchmark = false`
- `96-tap`: candidate mean final-hold reduction `-13.947876909392427 dB`, canonical `-12.947935486882955 dB`, delta `-0.9999414225094725 dB`
- `96-tap`: `0` positive candidate rounds, baseline-minus-candidate final-hold reduction `-23.966763143327633 dB`, `passes_benchmark = false`
- `112-tap`: candidate mean final-hold reduction `-13.287034587200743 dB`, canonical `-12.862969595980694 dB`, delta `-0.4240649912200496 dB`
- `112-tap`: `0` positive candidate rounds, baseline-minus-candidate final-hold reduction `-23.57141548303698 dB`, `passes_benchmark = false`

## Decision
- `discard`

## Conclusion
The recent promoted candidates all lose to canonical on mean final-hold reduction and never produce a positive source-only round.
The next useful step is to turn these reject reasons into a deterministic backtest gate.
