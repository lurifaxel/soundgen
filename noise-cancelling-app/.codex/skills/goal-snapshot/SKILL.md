---
name: goal-snapshot
description: Update dated goal snapshot files in docs/experiments whenever the active goal changes materially or is completed, aborted, or deemed impossible.
---

# Goal Snapshot

Use this skill when the active goal changes, when a goal is closed out, or when the user asks for the current goal file to be updated.

## Workflow

1. Read `docs/experiments/current_goal_template.md`.
2. Create or update a dated goal file in `docs/experiments/` using the current-goal filename style: `YYYY-MM-DD_HH-MM_current_goal_<readable-slug>.md` in UTC.
3. Copy the exact active Codex goal into the new file.
4. Do not paraphrase, compress, or infer missing wording.
5. Keep the file text identical to the goal the agent will execute, including objective, metric, boundary, success criteria, abort criteria, and validation path if present.
6. If there have been experiments since the last goal file, write a new dated file. Otherwise modify the last one.

## Rules

- Use the template as the container only.
- The stored goal must be the exact goal used for execution.
- Do not add commentary, summaries, or surrounding explanation unless those words are part of the goal itself.
