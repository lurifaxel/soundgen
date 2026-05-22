# ANC Generalization Implementation Plan

Goal: make the ANC POC more general-purpose by improving robustness across noise types, seeds, and path variations without breaking the working simulator loop.

## Working Rules

Follow this order for every step:

1. Make one bounded code change.
2. Verify the changed code with the smallest relevant check first.
3. Validate the broader behavior with the main regression/benchmark command.
4. Commit the change before starting the next step.

Do not move to the next step if verification fails.

## Step 1: Build a robust benchmark harness

Purpose:
- Stop optimizing for a single synthetic noise case.
- Evaluate performance across multiple noise families, seeds, and delay/path variations.

Implementation:
- Extend the simulator or optimizer input space to include multiple noise classes.
- Score mean reduction, median reduction, and worst-case reduction.
- Keep a fixed held-out validation set so the optimizer cannot overfit to the same scenarios every run.

Verification:
- Run targeted simulation checks for each noise family.
- Run `pytest noise-cancelling-app/tests/test_anc_simulation.py -q`.
- Run `python noise-cancelling-app/tests/optimize_sim.py`.

Validation:
- Confirm the reported best config performs reasonably across all scenarios, not just one.
- Check that the output JSON records both the best case and aggregate metrics.

Commit gate:
- Commit after the benchmark harness produces stable output and tests pass.

## Step 2: Add scenario detection and controller switching

Purpose:
- Avoid one fixed controller for all signal types.
- Route narrowband, broadband, transient, and drifting cases to different settings or modes.

Implementation:
- Add signal characterization metrics such as spectral flatness, crest factor, and temporal variance.
- Choose controller settings based on detected regime.
- Keep a conservative fallback path for ambiguous cases.

Verification:
- Add or update tests for each detected scenario type.
- Run the full simulation test suite.
- Run the optimizer against a mixed scenario set.

Validation:
- Confirm each scenario class improves relative to a single fixed baseline.
- Ensure the fallback does not regress the narrowband case.

Commit gate:
- Commit only after all scenario-class tests pass and the optimizer output remains stable.

## Step 3: Improve the realtime controller

Purpose:
- Make the realtime path less brittle and closer to the simulator behavior.

Implementation:
- Add better leakage/stability controls.
- Add secondary-path tracking if the runtime path changes.
- Introduce a hybrid feedforward/feedback approach if a reliable reference is available.

Verification:
- Run the offline simulator first.
- Run any realtime unit-level checks that do not require hardware.
- If hardware is available, run a short manual realtime validation pass.

Validation:
- Confirm the realtime mode does not oscillate or saturate.
- Confirm measured reduction is positive in the most favorable geometry.

Commit gate:
- Commit after the realtime change is stable in simulation and, where possible, on hardware.

## Step 4: Harden the optimization loop

Purpose:
- Make future iterations safer and easier to interpret.

Implementation:
- Save search mode, scenario mix, and validation statistics in the optimization output.
- Make the search progressively narrower only after the broad benchmark improves.
- Add explicit failure thresholds for unstable or regressing configs.

Verification:
- Run the optimizer twice in a row and confirm the adaptive narrowing behaves as expected.
- Run `pytest noise-cancelling-app/tests/test_anc_simulation.py -q`.

Validation:
- Confirm the optimization output is reproducible for the same seed set.
- Confirm it does not silently drift toward a single noise family.

Commit gate:
- Commit after the optimizer output and tests both remain stable across repeated runs.

## Step 5: Document the results

Purpose:
- Make the system understandable for future iterations.

Implementation:
- Update the README with the new benchmark workflow and scenario coverage.
- Record the current best-known configs and their validated scenario coverage.

Verification:
- Re-open the docs and confirm the workflow matches the actual commands.
- Re-run the smallest relevant check if any command changed.

Validation:
- Confirm the docs describe the general-purpose goal rather than a one-off pink-noise result.

Commit gate:
- Commit documentation last, after the code and benchmark behavior are stable.

## Suggested Execution Order

1. Step 1
2. Step 2
3. Step 3
4. Step 4
5. Step 5

## Current Status

- Step 1: complete.
- Step 2: complete.
- Step 3: complete.
- Step 4: complete.
- Step 5: complete.

## Successor Plan: General-Purpose Evaluation Loop

This checklist completed the first generalization pass: mixed synthetic scenarios, regime detection, realtime hardening, optimizer policy hardening, and documentation.

The next active implementation plan is `docs/general_purpose_anc_eval_loop_plan.md`. Use it to evolve the current test-evaluate-improve loop from a small synthetic optimizer into a product-grade evaluation harness that can support broader claims about general-purpose noise cancellation.

The successor plan adds:

- versioned scenario registries
- train, validation, real-validation, locked-test, and hardware-probe tiers
- human-review playback bundles and lightweight rubrics for quick human judgment
- lower-tail and per-regime scoring
- artifact and safety gates
- frozen baselines and leaderboard deltas
- reproducible run reports

Each phase in that plan keeps the same discipline as this file: implement one bounded change, verify it, validate behavior, then commit before moving on.
