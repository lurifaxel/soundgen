# Current Goal: LG default-source replay-gated stabilization

## Previous Goal
- The previous active goal was the LG default-source candidate smooth hold goal.
- Outcome: `discard`
- Status: the blanket transition smoother made the live hold worse, so the current best candidate still needs a narrower stabilization rule.

## Active Goal
1. Use the existing replay path to narrow the LG `default` stabilization rule before another live benchmark.
2. Keep the best candidate above the same-session canonical benchmark by at least `0.5 dB`.
3. Keep the candidate's per-round hold variance no worse than canonical.

## Current Success Criterion
- A replay pass over the latest LG hold artifacts separates better and worse transition rules before hardware reruns.
- A 3-round live benchmark with the selected rule completes against the same-session canonical LG benchmark.
- Candidate final-hold mean is at least `0.5 dB` above canonical.
- Candidate final-hold variance is no worse than canonical.

## Abort Criterion
- Replay cannot distinguish candidate transition rules on the latest saved LG artifacts.
- Prep fails twice before one canonical plus candidate set completes.
- Any required benchmark field regresses or disappears.
- Two completed candidate sets miss either the gain target or the variance target.
