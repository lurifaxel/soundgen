---
name: experiment-runner
description: Run and document repo experiments with a template-first workflow.
---

# Experiment Runner

Use this when a repo task is an experiment, measurement, or test run.

## Workflow

1. Read the repo `README.md`, `AGENTS.md`, and `docs/experiments/experiment_template.md`.
2. Make a copy of the template using the naming convention of `YYYY-MM-DD_HH-MM_<readable-slug>.md`. Fill in the template with the new experiment's details. Ensure the experiment is in line with th ecurrent active goal, as defined in the most recently dated goal file in `docs/experiments/`. Run the smallest test that can falsify the hypothesis.
3. Before the real experiment, run a controlled audio diagnostic: play a known tone from the JBL Flip 5, play a known tone from the Mac, and confirm the phone microphone can measure both the source and anti-source path. Do not start the main run until this diagnostic shows the hardware chain is alive.
4. Verify the target UI/device state before starting any run.
5. Record the exact command, commit, device, and artifact paths.
6. After the run, update the same note with results, decision, conclusion, and next step.
7. After every 4 completed experiment notes, create a new dated `docs/experiments/YYYY-MM-DD_HH-MM_<readable-slug>.md` `current_understanding` file from `docs/experiments/current_understanding_template.md` and fill it with the latest durable understanding, non-viable paths, plausible paths, algorithm overview, and domain terms.
8. If the result is surprising or borderline, rerun the baseline before changing anything else.
9. If the state is unexpected, stop and inspect before rerunning.
10. If a finding seems durable, add it to `docs/experiments/lessons.md`; keep the skill generic.
11. Consider the speed, accuracy and overall quality of the test harness, as used by the experiment. If you see a clear way to improve it, add a note with the recommendation, and if obviously usefule, implement it.

## Rules

- Be concise.
- Bias toward one change, one control, one metric.
