# Current Goal: LG default-source hold-margin improvement

## Previous Goal
- The previous active goal was the LG default-source acceptance benchmark.
- Outcome: `completed`
- Status: the canonical LG benchmark now runs repeatably and serves as the baseline comparator.

## Active Goal
1. Improve the canonical LG `default` 180 Hz 10-second hold.
2. Beat the same-session canonical benchmark by at least `0.5 dB`.
3. Preserve the repeatable report schema while testing the candidate.

## Current Success Criterion
- A bounded candidate command runs three rounds against the same LG `default` source.
- The report still includes source-only, cancellation, control, confirmation, and final-hold variance fields.
- Candidate final-hold mean is at least `0.5 dB` above the same-session canonical benchmark.
- Preferably, the candidate reaches at least `1.0 dB` with all three rounds still positive.

## Abort Criterion
- Prep fails twice before candidate execution starts.
- Required benchmark fields stop being produced.
- Two completed candidate benchmark sets miss the `0.5 dB` target.
- The canonical benchmark or report schema regresses.
