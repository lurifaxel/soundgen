# LG 180 Hz Hardware-Calibrated Final-Hold Gate

## Goal
Build a deterministic offline gate that predicts real 180 Hz final-hold hardware failure before another phone smoke test.

## Why now
The recent 128, 96, and 112 tap promotions all looked good offline, then failed on hardware.
The known promoted winner clears canonical by `0.5176402864759311 dB`, while the recent failures stay below `0.5 dB`.
That gives us a calibratable gate before any new phone smoke.

## Horizon
Three phases.

## Phase 1
Backtest recent promotion artifacts.
Join offline scores, canonical results, and hardware final-hold outcomes.

## Phase 2
Create a calibrated gate that rejects the three known failed promotions and admits the known positive winner without hard-coding candidate IDs.

## Phase 3
Screen a materially different candidate family through that gate.
Only then run one bounded hardware smoke.

## Success criteria
The gate rejects all three failed promotions.
The gate admits the known promoted winner.
A new candidate clears the `0.5 dB` canonical-delta threshold.
The first hardware smoke after gate admission is not worse than canonical.

## Abort criteria
Abort if the artifacts cannot be joined.
Abort if the gate only memorizes failed profiles.
Abort if no candidate clears the calibrated gate after two bounded search passes.
Abort immediately if the promoted smoke fails versus canonical.

## First step
Create a no-hardware backtest report over the recent 180 Hz promotion artifacts.
It should emit reject reasons for each failed candidate.
