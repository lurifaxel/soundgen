# Agent Instructions

Goal: build a Mac and Android noise-cancelling POC that measurably reduces noise for a user at their computer.

Use `docs/runbook.md` as the source of truth for milestones, prerequisites, and run commands.

## Operating Rules

- Prefer deterministic, repeatable, one-shot workflows.
- Keep experiment setup, inputs, outputs, and calibration explicit.
- Reduce runtime, supervision, and token cost when possible.
- Improve noisy manual procedures instead of working around them.
- Verify code changes with the relevant test suite before completion.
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

When the active goal changes, completes, aborts, or becomes impossible, update a dated goal snapshot.

## Git Workflow

- Check `git status --short` before staging.
- Stage only files changed for the current task.
- Leave unrelated user changes untouched.
- Commit with a concise message that names the intent.
- Push the current branch after the commit succeeds.
