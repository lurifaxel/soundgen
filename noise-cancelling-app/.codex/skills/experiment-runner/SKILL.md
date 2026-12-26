---
name: experiment-runner
description: Run and document repo experiments with a template-first workflow.
---

# Experiment Runner

Use this when a repo task is an experiment, measurement, or test run.

## Workflow

1. Read the repo `README.md`, `AGENTS.md`, and `docs/experiments/experiment_template.md`.
2. Make a copy of the template using the naming convention of `YYYY-MM-DD_HH-MM_<readable-slug>.md`. Fill in the template with the new experiment's details. Ensure the experiment is in line with the current active goal, as defined in the most recently dated goal file in `docs/experiments/`. Run the smallest test that can falsify the hypothesis.
3. When the run touches the phone or speakers, run the setup first: `./.venv/bin/python scripts/prepare_phone_testbed.py`. Do not start the main run until it reports `ok: true`.
4. Cancel with `./.venv/bin/python scripts/run_quiet.py` (see `docs/runbook.md`).
5. Without hardware, use `./.venv/bin/python -m noise_cancelling.simulate`, and say that the result is simulated.
6. Verify the target UI/device state before starting any run.
7. Record the exact command, commit, device, setup command, and artifact paths.
8. After the run, update the same note with results, decision, conclusion, and next step.
9. When the direction of the work changes, or the person asks, create a new dated `docs/experiments/YYYY-MM-DD_HH-MM_<readable-slug>.md` `current_understanding` file from `docs/experiments/current_understanding_template.md` and fill it with the latest durable understanding, non-viable paths, plausible paths, algorithm overview, and domain terms.
10. If the result is surprising or borderline, rerun the baseline before changing anything else.
11. If the state is unexpected, stop and inspect before rerunning.
12. If a finding seems durable, add it to `docs/experiments/lessons.md`; keep the skill generic.
13. Consider the speed, accuracy and overall quality of the test harness, as used by the experiment. If you see a clear way to improve it, add a note with the recommendation, and if obviously useful, implement it once the result has been reported.

## Rules

- Be concise. For a quick run, a few lines are enough: what ran, the command and commit, the result and the
  next step. Fill the other template headings only where they say something.
- Every run gets a note, but the note never delays the next run.
- Bias toward one change, one control, one metric.
