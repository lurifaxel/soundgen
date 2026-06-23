---
name: goal-formulator
description: Formulate or refine a Codex goal from repo evidence using SMART metrics and an explicit autonomous boundary.
---

# Goal Formulator

Use this when the user wants a Codex goal written or rewritten in a way that an autonomous coding agent can execute.

## Workflow

1. Read the top of `README.md`.
2. Read the latest relevant `current_goal` and `current_understanding` notes in `docs/experiments/`.
3. Read the newest experiment notes that explain the current blocker or recent strategic turns.
4. Decide whether the next goal is compatible with the README ideal outcome and workflow directives.
5. Formulate one goal using three pillars:
   - **Objective**: what the system should accomplish.
   - **Metric**: how the system itself can tell better from worse.
   - **Boundary**: how far the loop can run before it must come back for review.
6. Make the metric SMART:
   - specific to one primary outcome
   - measurable by the repo or hardware
   - achievable in one bounded pass
   - relevant to the ideal outcome
   - time-bound or round-bound
7. Keep the boundary concrete:
   - define the maximum offline or hardware passes
   - define when the loop must stop and report back
   - define the handoff from offline validation to hardware validation when hardware is needed
8. Prefer one goal, one primary metric, and a small set of guardrails.
9. If the evidence shows the requested goal would drift from the ideal outcome or ignore a settled blocker, say so and reframe it.

## Output Shape

Return a concise goal draft with these parts:

- `Objective`
- `Metric`
- `Boundary`
- `Success criteria`
- `Abort criteria`
- `Validation path`

## Rules

- Do not use vague success language.
- Do not write metrics that only a human can judge.
- Do not hide the stop condition in prose.
- Do not optimize for the easiest passing target.
- Do not replace the primary objective with a narrower internal benchmark win.
- If replay, simulation, or another offline surrogate exists, use it before hardware for algorithm changes.
- Keep hardware as validation, not the first search step.

