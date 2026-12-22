# 0005: Organise the code by the steps of cancelling

Status: accepted. Date: 2026-12-22.

## Context

The live canceller was a few files among sixty from earlier experiments, the largest over
3000 lines. A newcomer could not find how a tone gets cancelled.

## Decision

- One package, `noise_cancelling/`, with a folder per step: listen, solve, play, track, check.
- Each file opens with its purpose and main function; details follow (outline first).
- `scripts/` holds only thin commands.
- Superseded code, tests, notes and recordings are in `archive/`, outside tests and lint.
- CI fails on cognitive complexity above 15 or a source file above 500 lines.

## Consequences

- Command names and behaviour are unchanged; old and new gave identical reports in a
  simulated room. Not yet run on hardware since the move.
- Archived code does not run without checking out an earlier commit.
