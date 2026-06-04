---
name: experiment-runner
description: Run and document repo experiments with a template-first workflow.
---

# Experiment Runner

Use this when a repo task is an experiment, measurement, or test run.

## Workflow

1. Read the repo `README.md`, `AGENTS.md`, and `docs/experiments/experiment_template.md`.
2. Make a copy of the template using the naming convention of `YYYY-MM-DD_HH-MM_<readable-slug>.md`. Fill in the template with the new experiment's details. Ensure the experiment is in line with the current active goal, as defined in the most recently dated goal file in `docs/experiments/`. Run the smallest test that can falsify the hypothesis.
3. For phone/Mac demo-path experiments, prefer the wrapper `./.venv/bin/python scripts/run_phone_experiment.py` so setup, diagnostic, the main run, and the final summary happen as one bounded command. Use it to route the Mac output, set the Mac system output volume to a known audible level, configure `adb reverse`, start or reuse the phone server, start or reuse Metro, launch the Android dev client, enable the mic meter, and verify the phone heartbeat before the main run begins. Do not start the main run until the wrapper reports the prep and diagnostic steps as healthy.
4. If you are not using the wrapper, run the deterministic hardware prep command first when the run touches the phone/Mac demo path: `./.venv/bin/python scripts/prepare_phone_testbed.py`. Use it to route the Mac output, set the Mac system output volume to a known audible level, configure `adb reverse`, start or reuse the phone server, start or reuse Metro, launch the Android dev client, enable the mic meter, and verify the phone heartbeat. Do not start the main run until this setup command reports `ok: true`.
5. After the setup command, still run the controlled audio diagnostic: play a known tone from the JBL Flip 5, play a known tone from the Mac, and confirm the phone microphone can measure both the source and anti-source path. Do not start the main run until this diagnostic shows the hardware chain is alive.
6. For algorithm-learning experiments on the static `140 Hz` benchmark, prefer the paired learning trial `./.venv/bin/python scripts/run_phone_140hz_learning_trial.py` over the single predictive run. It should use the fixed quiet baseline already validated in the README, reuse one health diagnostic, compare frozen vs predictive in one bounded run, and replay the predictive controller offline from the saved telemetry.
7. For the lighter predictive single-run path, keep the built-in source-visibility self-calibration disabled when the source baseline is already known and reproducible. Use self-calibration only when the experiment explicitly needs to discover a new usable source level.
8. Verify the target UI/device state before starting any run.
9. Record the exact command, commit, device, setup command, and artifact paths.
10. After the run, update the same note with results, decision, conclusion, and next step.
11. After every 4 completed experiment notes, create a new dated `docs/experiments/YYYY-MM-DD_HH-MM_<readable-slug>.md` `current_understanding` file from `docs/experiments/current_understanding_template.md` and fill it with the latest durable understanding, non-viable paths, plausible paths, algorithm overview, and domain terms.
12. If the result is surprising or borderline, rerun the baseline before changing anything else.
13. If the state is unexpected, stop and inspect before rerunning.
14. If a finding seems durable, add it to `docs/experiments/lessons.md`; keep the skill generic.
15. Consider the speed, accuracy and overall quality of the test harness, as used by the experiment. If you see a clear way to improve it, add a note with the recommendation, and if obviously useful, implement it.

## Rules

- Be concise.
- Bias toward one change, one control, one metric.
