---
name: goal-snapshot
description: Update dated goal snapshot files in docs/experiments whenever the active goal changes materially or is completed, aborted, or deemed impossible.
---

# Goal Snapshot

Use this skill when the active goal changes, when a goal is closed out, or when the user asks for the current goal file to be updated.

## Workflow

1. Read `docs/experiments/current_goal_template.md`.
2. Create or update a dated goal file in `docs/experiments/` using the same filename style as experiment notes: `YYYY-MM-DD_HH-MM_<readable-slug>.md` in UTC.
3. Capture:
   - current active goal
   - current success criterion
   - previous goal
   - previous goal outcome/status: `completed`, `aborted`, or `impossible` / `blocked`
   - short goal history or notes if needed
4. Keep the goal file short and aligned with the experiment timeline.
5. If the goal change is material, write a new dated file instead of overwriting the earlier one so the goal history stays visible.

## Rules

- Use the template; do not freehand a different structure.
- Keep the snapshot concise.
- Prefer one snapshot per goal change.
- If the active goal is only being refined slightly, update the current dated goal file.
- If the goal is being replaced, add a new dated goal file and mark the previous goal appropriately.
