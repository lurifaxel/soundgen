# Current Goal: Replay-Backed Durable Hold Controller for LG Default

## Previous Goal
- The previous active goal was the replay-backed durable hold controller for LG default.
- Outcome: `completed`
- Status: replay now selects the hardware-valid threshold band, and the five-round hardware benchmark passed.

## Active Goal
- No active goal.
- The replay-backed durable hold controller is established as the next reusable path for LG default hold validation.

## Current Success Criterion
- Replay ranks a durable controller first or tied first.
- The selected controller stays within the hardware-valid threshold band around `min_confidence_db=3` and `min_stability_score=0.25`.
- A five-round LG benchmark beats canonical by at least `0.5 dB` on mean final-hold reduction.
- The candidate controller remains stable enough to keep variance bounded across the validation set.

## Result
- Replay now selects `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.5625`.
- A replay-driven five-round LG benchmark with that controller passed the benchmark gate.
- Mean final-hold reduction beat canonical by `2.13 dB` across five rounds.

## Abort Criterion
- The replay-selected controller stops matching the hardware-valid band.
- Five-round hardware validation falls back below the benchmark gate.
- The replay ranking or benchmark schema regresses.
