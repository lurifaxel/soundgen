# Current Goal: LG default-source hold pulse stabilization

## Previous Goal
- The previous active goal was the LG default-source hold-margin improvement.
- Outcome: `active`
- Status: the benchmark and sweep are in place, but the hold still pulses and needs stabilization.

## Active Goal
1. Stabilize the LG `default` 180 Hz 10-second final hold.
2. Reduce the visible anti-noise pulsing without changing the benchmark schema.
3. Keep the same-session canonical comparison intact.

## Current Success Criterion
- A bounded candidate run completes against the same-session canonical LG benchmark.
- The report still includes source-only, cancellation, control, confirmation, and final-hold variance fields.
- Final-hold pulsing is reduced enough that the candidate is smoother across segment cadence.
- Candidate final-hold variance improves without losing the current hold-margin path.

## Abort Criterion
- Prep fails twice before one canonical plus candidate set completes.
- Required benchmark fields stop being produced.
- The candidate makes the pulsing worse in two completed sets.
- The canonical benchmark or report schema regresses.
