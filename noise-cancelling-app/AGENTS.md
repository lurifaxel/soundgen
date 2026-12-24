# Agent Instructions

The goal is at the top of [README.md](README.md#goal). Read it first, and change it only there.

Use `docs/runbook.md` as the source of truth for milestones, prerequisites, and run commands.

## Operating Rules

- Prefer deterministic, repeatable, one-shot workflows.
- Keep experiment setup, inputs, outputs, and calibration explicit.
- Reduce runtime, supervision, and token cost when possible.
- Improve noisy manual procedures instead of working around them.
- Verify code changes with the relevant test suite and `tools/lint.sh` before completion.
- Write outline first: a file opens with what it does and its main function; details follow.
- Put code in the folder of the step it serves; see `docs/architecture.md`.
- Nothing may import from `archive/`.
- Create an ADR in `docs/adrs/` for larger design changes.
- Commit and push implementation, experiment, and documentation changes.

## Before Runs

Before starting the GUI, phone app, or experiments, verify prerequisites from `docs/runbook.md`.

For phone/Mac runs, use:

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py
```

If prerequisites cannot be confirmed, stop and ask.

## Experiment Notes

Before starting or changing an experiment, create or update a note in `docs/experiments/`.

Use this filename format:

```text
YYYY-MM-DD_HH-MM_<readable-slug>.md
```

Use UTC for the timestamp.

Every run on real hardware gets a note: also one the person starts themselves, a quick check, a
diagnostic or a throwaway measurement. If the note was not written beforehand, write it from the saved
results as part of reading them, and say in it that it was written afterwards. Report a run's results
only together with its note.

Follow `.codex/skills/experiment-runner/SKILL.md` for what goes in the note, when to add to
`docs/experiments/lessons.md` and when a new current-understanding summary is due.

When the active goal changes, completes, aborts, or becomes impossible, update a dated goal snapshot.

## Git Workflow

- Check `git status --short` before staging.
- Stage only files changed for the current task.
- Leave unrelated user changes untouched.
- Commit with a concise message that names the intent.
- Push the current branch after the commit succeeds.
