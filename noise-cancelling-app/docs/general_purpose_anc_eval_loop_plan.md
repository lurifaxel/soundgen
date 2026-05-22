# General-Purpose ANC Evaluation Loop Plan

Goal: evolve the current test-evaluate-improve loop into a serious benchmark and optimization system for general-purpose noise cancellation. The loop should reward controllers that reduce many kinds of noise while staying stable, causal, low-latency, and minimally destructive to wanted sound.

## Current Gap

The current loop is useful, but still too small to tell us whether the system is becoming broadly good:

- It uses a small synthetic scenario matrix.
- It scores mainly on RMS-style dB reduction.
- It has train and validation scenarios, but no locked test set.
- It does not yet use real environmental recordings.
- It does not measure perceptual quality, output loudness, true peak, convergence time, or audible artifacts.
- It does not compare against frozen baselines or report confidence intervals.
- It does not run hardware-in-loop checks.

The next loop needs to behave less like a parameter search and more like a product-grade evaluation harness.

## Target Loop

Every improvement iteration should run this sequence:

1. `unit`: fast deterministic checks for DSP primitives, classifier behavior, and optimizer policy.
2. `smoke`: tiny simulation suite that must complete quickly after every code edit.
3. `synthetic_train`: randomized synthetic scenarios used by the optimizer.
4. `synthetic_validation`: fixed held-out synthetic scenarios used to decide whether a candidate is acceptable.
5. `real_validation`: fixed real recordings from external or locally captured noise datasets.
6. `locked_test`: rarely-run frozen scenarios that are never used to tune parameters.
7. `hardware_probe`: short manual or semi-automated run on actual mic/speaker hardware.

Only `synthetic_train` should drive optimization. All other tiers are gates.

## Scenario Registry

Create a versioned scenario registry, for example:

- `noise-cancelling-app/benchmarks/scenarios/synthetic_train.json`
- `noise-cancelling-app/benchmarks/scenarios/synthetic_validation.json`
- `noise-cancelling-app/benchmarks/scenarios/real_validation.json`
- `noise-cancelling-app/benchmarks/scenarios/locked_test.json`

Each scenario should declare:

- `id`
- `noise_family`
- `seed`
- `duration_sec`
- `sample_rate`
- `primary_path_delay_samples`
- `secondary_path_taps`
- `secondary_decay`
- `snr_db`
- `noise_level_dbfs`
- `geometry_id`
- `reference_mode`
- `expected_regime`
- `tags`

This makes the benchmark auditable. If a score changes, we can tell whether the algorithm improved or the benchmark moved.

## Noise Coverage

Synthetic noise families:

- white
- pink
- brown
- band-limited low-frequency rumble
- HVAC-like tonal plus broadband noise
- impulse and burst noise
- amplitude-modulated noise
- drifting frequency hum
- multi-tone machinery noise
- mixed speech-like background

Real recordings:

- local room recordings from the target MacBook or external USB mic
- DEMAND multichannel environmental recordings
- AudioSet-derived environmental classes where licensing and raw audio access allow it
- Microsoft DNS Challenge style speech-plus-noise material for artifact and over-suppression checks

The general-purpose claim should only be made per coverage class. For example: "robust across stationary environmental noise and low-frequency rumble" is a defensible claim; "all noise" is not.

## Metrics

Primary objective:

- maximize the lower tail of performance, not the best case
- rank by validation `p10_reduction_db` or `min_regime_p10_reduction_db`
- use mean score only as secondary information

Core reduction metrics:

- broadband RMS reduction
- band-limited reduction by octave or product-relevant bands
- low-frequency reduction below 300 Hz
- post-cancellation residual level
- convergence time to stable reduction

Robustness metrics:

- worst-case scenario reduction
- p10 and p25 reduction
- per-regime floor
- standard deviation across seeds
- sensitivity to secondary-path variation
- sensitivity to latency variation

Safety and artifact metrics:

- speaker output RMS and peak
- true peak or inter-sample peak estimate
- clipping count
- output saturation ratio
- final weight RMS
- weight growth rate
- residual spectral spikes
- instability or oscillation detector

Perceptual and preservation metrics:

- loudness-normalized residual difference
- speech/music preservation when wanted signal is present
- no-signal behavior: output should decay toward silence
- subjective listening samples for top candidates

## Score Shape

Do not use a single naive average. Use hard gates plus a robust objective.

Candidate gates:

- validation worst case must be greater than or equal to `0 dB`
- no scenario may clip
- output saturation ratio must stay below a fixed threshold
- final weight RMS must stay below a fixed threshold
- no-signal output must decay rather than grow
- per-regime p10 must beat the frozen baseline

Ranking objective:

```text
score =
  0.40 * validation_p10_reduction_db
  + 0.25 * validation_median_reduction_db
  + 0.20 * min_regime_p10_reduction_db
  + 0.10 * low_frequency_reduction_db
  - 0.05 * instability_penalty
```

The exact weights can change, but the principle should not: lower-tail robustness matters more than peak wins.

## Baselines

Keep frozen baselines in the benchmark output:

- no cancellation
- fixed anti-phase tone
- current realtime NLMS controller
- best-known robust controller from the previous release
- oracle-ish upper bound in simulation where secondary path is known

Every candidate should report:

- absolute score
- delta versus no cancellation
- delta versus previous best
- delta versus frozen baseline

This prevents the loop from celebrating movement that does not matter.

## Optimization Strategy

Use staged search:

1. coarse random or grid search across safe controller bounds
2. adaptive local search around candidates that pass all gates
3. stress-test top candidates on validation and locked test sets
4. only then update the "best known" controller

Avoid optimizing on the locked test set. It should exist to catch overfitting, not to tune.

## Reports

Each run should write a directory like:

- `runs/eval/<timestamp>/summary.json`
- `runs/eval/<timestamp>/leaderboard.csv`
- `runs/eval/<timestamp>/per_scenario.json`
- `runs/eval/<timestamp>/plots/*.png`
- `runs/eval/<timestamp>/audio_examples/*.wav`

The summary should include:

- git commit
- scenario registry version
- optimizer mode
- candidate configs
- aggregate metrics
- per-regime metrics
- baseline comparisons
- pass/fail gates
- top failure examples

## Implementation Phases

### Phase 1: Scenario registry

Implementation:

- Move hardcoded scenarios out of `tests/optimize_sim.py`.
- Add JSON scenario files under `benchmarks/scenarios/`.
- Add a small loader with validation.

Verification:

- Unit tests for registry loading.
- Existing `pytest noise-cancelling-app/tests -q`.

Validation:

- Current optimizer results should be reproducible from registry files.

Commit gate:

- Commit after tests pass and old benchmark behavior is preserved.

### Phase 2: Metrics expansion

Implementation:

- Add band-limited reduction metrics.
- Add output RMS, peak, clipping, saturation ratio, convergence time, and weight-growth metrics.
- Add no-signal safety scenarios.

Verification:

- Unit tests for each metric on known signals.
- Full test suite.

Validation:

- Benchmark output should show at least one scenario-level metric beyond dB reduction.

Commit gate:

- Commit after metrics are tested and written to JSON.

### Phase 3: Real-noise validation set

Implementation:

- Add local support for loading WAV scenarios.
- Add a small curated `real_validation` set or instructions for fetching external datasets.
- Keep large audio out of git unless deliberately approved.

Verification:

- Unit tests with tiny checked-in fixture WAVs.
- Full test suite.

Validation:

- Benchmark can run synthetic validation and real validation separately.

Commit gate:

- Commit code and small fixtures only.

### Phase 4: Baseline and locked-test reports

Implementation:

- Add frozen baseline controllers.
- Add locked-test scenario files.
- Add leaderboard output with deltas versus baselines.

Verification:

- Unit tests for baseline comparison math.
- Full test suite.

Validation:

- Benchmark output shows whether the candidate beats baselines per regime.

Commit gate:

- Commit after baseline report is reproducible.

### Phase 5: Hardware probe workflow

Implementation:

- Add `benchmarks/hardware_probe.py` or a CLI mode that runs a short repeatable mic/speaker check.
- Save report, WAVs, config, latency, and selected controller profile.

Verification:

- Dry-run mode without hardware.
- Full test suite.

Validation:

- Manual run on real hardware with saved artifacts.

Commit gate:

- Commit after dry-run passes; hardware artifacts remain untracked unless intentionally curated.

### Phase 6: Release-quality gate

Implementation:

- Add a command such as `python benchmarks/run_eval.py --tier release`.
- The release tier runs tests, validation, locked test, and report generation.
- It exits nonzero if any gate fails.

Verification:

- CI-style local run.

Validation:

- A release candidate can be accepted or rejected by one command.

Commit gate:

- Commit after the release-tier command works from a clean checkout.

## External References

- Kuo and Morgan, ["Active noise control: a tutorial review"](https://doi.org/10.1109/5.763310), Proceedings of the IEEE, 1999. Useful for ANC topology and FxLMS grounding.
- Widrow et al., ["Adaptive Noise Cancelling: Principles and Applications"](https://doi.org/10.1109/PROC.1975.10036), Proceedings of the IEEE, 1975. Useful for adaptive filtering limits and the role of a correlated reference input.
- ITU-R BS.1770, ["Algorithms to measure audio programme loudness and true-peak audio level"](https://www.itu.int/rec/R-REC-BS.1770). Useful for loudness and true-peak style safety metrics.
- DEMAND, [Diverse Environments Multichannel Acoustic Noise Database](https://doi.org/10.5281/zenodo.1227121). Useful for real multichannel environmental validation.
- [AudioSet](https://research.google.com/audioset/index.html), Google Research. Useful as a broad sound-event taxonomy and potential source list for environmental categories.
- Interspeech 2020 Deep Noise Suppression Challenge, ["Datasets, Subjective Testing Framework, and Challenge Results"](https://arxiv.org/abs/2005.13981). Useful for real/synthetic split discipline and subjective evaluation lessons.

## Definition of Success

The loop is suitable for "best general-purpose ANC this repo can produce" when:

- optimization only trains on train scenarios
- validation and locked tests are separate
- real recordings are part of validation
- each result is compared against frozen baselines
- per-regime lower-tail performance is reported
- output safety and artifact gates can fail a candidate
- the benchmark produces reproducible JSON and human-readable reports
- a hardware probe confirms that simulator gains do not hide impossible latency or path assumptions
