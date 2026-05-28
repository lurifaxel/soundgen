---
name: experiment-runner
description: Run and document repo experiments with a template-first workflow.
---

# Experiment Runner

Use this when a repo task is an experiment, measurement, or test run.

## Workflow

1. Read the repo `README.md`, `AGENTS.md`, and `docs/experiments/experiment_template.md`.
2. Fill the template before the run: purpose, hypothesis, control, variable, primary metric, stop condition, setup, run command, expected failure mode.
3. Before the real experiment, run a controlled audio diagnostic: play a known tone from the JBL Flip 5, play a known tone from the Mac, and confirm the phone microphone can measure both the source and anti-source path. Do not start the main run until this diagnostic shows the hardware chain is alive.
4. Verify the target UI/device state before starting any run.
5. Run the smallest test that can falsify the hypothesis.
6. Record the exact command, commit, device, and artifact paths.
7. After the run, update the same note with results, decision, conclusion, and next step.
8. After every 4 completed experiment notes, create a new dated `docs/experiments/YYYY-MM-DD_HH-MM_<readable-slug>.md` `current_understanding` file from `docs/experiments/current_understanding_template.md` and fill it with the latest durable understanding, non-viable paths, plausible paths, algorithm overview, and domain terms.
9. If the result is surprising or borderline, rerun the baseline before changing anything else.
10. If the state is unexpected, stop and inspect before rerunning.
11. If a finding looks durable, add it to `docs/experiments/lessons.md`; keep the skill generic.

## Keep it short

- Use the template headings.
- Prefer one note per run.
- Do not start a test until the UI/state matches the intended experiment.
- The diagnostic check is additive: it does not replace any other prerequisites or device-state checks already required by the repo docs.
- Bias toward one change, one control, one metric.
