# Where the time of a run goes

Written afterwards, from the `events.jsonl` of the sessions of 2026-12-25 and 26 on the Mac (read, nothing run or
played).

## Status
- `done`

## Purpose
Why runs take so long, and what can be cut.

## Results
- A run that needs nobody (one spot) took 107 to 131 s when nothing was repeated, and 217 s with one failed hold
  and a volume raise (`20261226-102555-945681`). Runs at both ears took 240 to 390 s, 60 to 120 s of it waiting
  for Enter.
- **Waiting for the phone's raw recording took 30 to 45% of each run** (about 90 s of the 240 to 390 s runs: a
  quarter to a third): 3.1 to 3.3 s after every reading, over USB as
  over Wi-Fi, against 1.0 to 1.7 s for the reading itself. Only a later check of a doubtful reading uses it.
- In the 217 s run: 26 readings (40 s) and their recordings (86 s), two speaker tests (about 19 s each), 20 s of
  cancelling before the check, 3 s of listening.

## Conclusion
The phone's raw sound is now kept only with `--phone-audio`. Expected, not yet measured on the Mac: about 3 s less
for each reading, so about 40 s less in a clean one-spot run.

## Decision
`promote`.

## Next step
Time the next run on the Mac. Then: the double wait before each reading, the speaker test's three rounds, and
`--hold-sec` 20 in test runs.
