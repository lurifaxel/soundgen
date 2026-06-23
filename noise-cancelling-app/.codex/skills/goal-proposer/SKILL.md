---
name: goal-proposer
description: Propose the next repo goal from README, recent goal state, and recent experiments using a GPT-5.5 XHIGH sub-agent.
---

# Goal Proposer

Use this when the user wants the next active goal, a refreshed goal after a run, or a concise proposal for what the coding agent should do next.

## Workflow

1. Read the top of `README.md`, especially the ideal outcome, workflow directives, and prerequisites.
2. Read the five latest dated `current_goal` note in `docs/experiments/`.
3. Read the five latest dated `current_understanding` note in `docs/experiments/`.
4. Read the most recent experiment notes after those snapshots, enough to identify the current blocker and any durable wins.
5. Summarize the current state in a few bullets:
   - ideal outcome alignment
   - what was just proven
   - what is still plausible
   - what is the current blocker or main impediment on the path to the ideal outcome
   - whether a simulation, replay, or other offline surrogate exists for the next algorithm change
6. Spawn one sub-agent with:
   - `agent_type: explorer`
   - `model: gpt-5.5`
   - `reasoning_effort: xhigh`
7. Give the sub-agent only the current-state excerpts and ask for one proposed next goal, not a menu of options. The goal must be attempt to overcome the current blocker.
8. Require the sub-agent to return:
   - a goal title
   - a one-sentence objective
   - success criteria that a coding agent can verify
   - abort criteria that are concrete and non-overlapping
   - the first bounded experiment or implementation step
9. Review the draft against the README and the recent evidence. Reject any proposal that:
   - drifts away from the ideal outcome
   - ignores a settled blocker
   - lacks measurable success criteria
   - lacks clear stop conditions
   - depends on vague future discovery instead of a bounded next step
   - chooses hardware iteration when a useful simulation, replay, or offline surrogate is available for the algorithm change
10. Return one concise recommendation in this shape:
   - `Goal`
   - `Why now`
   - `Success criteria`
   - `Abort criteria`
   - `First step`

## Rules

- Prefer one goal, not several.
- Keep the proposal specific enough that a coding agent can start work immediately.
- Keep implementation detail out of the goal unless it is the actual blocker.
- Prefer simulation, replay, or other offline surrogate work for algorithm improvement goals.
- Use hardware tests as validation for simulation-backed algorithm changes.
- If the goal is set as the active goal, before working on it, hand it off to the goal-snapshot workflow.
- If the evidence says the current direction is still blocked, say so plainly and carry that blocker into the proposed goal.
