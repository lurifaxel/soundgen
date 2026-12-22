# LG 180 Hz Hardware-Calibrated Source-Only Gate

## Goal
Build a deterministic offline gate that predicts real 180 Hz final-hold hardware failure before another phone smoke test.

## Why now
The recent 128, 96, and 112 tap promotions all looked good offline, then failed on hardware.
Canonical should stay as a guardrail.
The primary comparison should be absolute source-only reduction.
The recent promotions still fail that absolute test on hardware.
That gives us a calibratable gate before any new phone smoke.

## Horizon
Three phases.

## Phase 1
Backtest recent promotion artifacts.
Join offline scores, canonical results, and hardware final-hold outcomes.

## Phase 2
Create a calibrated gate that rejects the three known failed promotions without hard-coding candidate IDs.
The gate should require positive source-only final-hold reduction and keep canonical as a guardrail.

## Phase 3
Screen a materially different candidate family through that gate.
Only then run one bounded hardware smoke.

## Success criteria
The gate rejects all three failed promotions.
A stable 48-tap baseline ranks no worse than those failures.
A new candidate predicts positive source-only final-hold reduction.
The first hardware smoke after gate admission is positive versus source-only.

## Abort criteria
Abort if the artifacts cannot be joined.
Abort if the gate only memorizes failed profiles.
Abort if no candidate clears the calibrated gate after two bounded search passes.
Abort immediately if the promoted smoke fails versus source-only.

## First step
Create a no-hardware backtest report over the recent 180 Hz promotion artifacts.
It should emit reject reasons for each failed candidate.
