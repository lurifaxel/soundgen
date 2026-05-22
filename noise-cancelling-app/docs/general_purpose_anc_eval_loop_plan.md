# General-Purpose ANC Evaluation Loop Plan

Goal: evolve the current test-evaluate-improve loop into a serious benchmark and optimization system for smartphone-adjacent personal noise cancellation. The loop should reward controllers that create a useful local quiet zone near the user while staying stable, causal, low-latency, safe, and minimally destructive to wanted sound.

## Product Target

The first serious product milestone is:

```text
A smartphone placed within roughly arm's reach can reduce steady low-frequency environmental noise at the user's head position, while avoiding clipping, instability, distracting artifacts, and unsafe masking of important sounds.
```

This is deliberately narrower than "cancel all noise." A phone can maybe improve a small local region near the user. It should not claim whole-room cancellation or reliable cancellation for high-frequency, moving-source, or moving-listener cases until those cases are represented in validation and locked-test tiers.

## Repository Strategy

Keep the current Python work. It becomes the offline DSP lab, reference implementation, scenario generator, benchmark harness, optimizer, and regression suite.

Build the mobile product path beside it:

```text
Current Python repo
  -> offline reference implementation
  -> scenario generator
  -> benchmark/evaluation authority
  -> produces candidate configs and expected metrics

Future mobile prototype
  -> React Native UX for calibration, placement guidance, controls, and reports
  -> native realtime audio backend for low-latency duplex audio
  -> shared DSP boundary, eventually shared C++ for Python/mobile parity
  -> logs measurements back into the benchmark report format
```

React Native is the right layer for product experience and fast phone iteration. It should not own sample-by-sample ANC processing. The realtime ANC loop should run in native audio code: `AVAudioEngine` or lower-level Core Audio on iOS, and Oboe/AAudio on Android. The long-term target is a shared DSP core used by the Python benchmark and mobile runtime.

## Smartphone Product Validation Contract

The system is considered improved only when measured reduction improves at an ear-position experience microphone, not merely at the phone microphone.

The system may claim cancellation only for noise families, phone placements, distances, orientations, rooms, and frequency bands represented in validation and locked-test tiers.

If the phone cannot produce stable reduction for a scenario, the acceptable behavior is to stop ANC, guide placement, lower aggressiveness, or switch to masking. Making the sound louder, sharper, more tonal, less stable, or less safe is a failure.

The app should support guided user nudging. Placement, orientation, and user-selected strength are part of the product, not incidental details.

## Current Gap

The current loop is useful, but still too small to tell us whether the system is becoming broadly good:

- It uses a small synthetic scenario matrix.
- It scores mainly on RMS-style dB reduction.
- It has train and validation scenarios, but no locked test set.
- It does not yet use real environmental recordings.
- It does not measure perceptual quality, output loudness, true peak, convergence time, or audible artifacts.
- It does not compare against frozen baselines or report confidence intervals.
- It does not run hardware-in-loop checks.
- It does not yet distinguish the phone control microphone from the user's listening position.
- It does not model phone placement, speaker orientation, or user distance.
- It does not yet capture mobile latency, speaker limits, OS audio constraints, battery/thermal constraints, or UX fallback behavior.
- It does not yet define safe user controls such as cancellation strength, focus mode, quiet-spot retuning, or masking blend.
- It does not yet make it easy for a human to quickly listen, compare, and judge candidate quality with a small curated playback bundle.

The next loop needs to behave less like a parameter search and more like a product-grade evaluation harness.

## Target Loop

Every improvement iteration should run this sequence:

1. `unit`: fast deterministic checks for DSP primitives, classifier behavior, and optimizer policy.
2. `smoke`: tiny simulation suite that must complete quickly after every code edit.
3. `synthetic_train`: randomized synthetic scenarios used by the optimizer, including phone-style secondary paths and placement variation.
4. `synthetic_validation`: fixed held-out synthetic scenarios used to decide whether a candidate is acceptable.
5. `phone_placement_validation`: fixed phone placement and ear-position scoring scenarios.
6. `real_validation`: fixed real recordings from external or locally captured noise datasets.
7. `human_review`: short playback-based review of curated candidate examples using a simple rubric and pairwise comparison.
8. `mobile_probe`: short repeatable run on actual phone hardware that measures latency, clipping, output limits, and control stability.
9. `locked_test`: rarely-run frozen scenarios that are never used to tune parameters.
10. `hardware_probe`: optional deeper bench run with external measurement mics, dummy-head/ear-position mics, and calibrated speakers.

Only `synthetic_train` should drive optimization. All other tiers are gates.

## Scenario Registry

Create a versioned scenario registry, for example:

- `noise-cancelling-app/benchmarks/scenarios/synthetic_train.json`
- `noise-cancelling-app/benchmarks/scenarios/synthetic_validation.json`
- `noise-cancelling-app/benchmarks/scenarios/phone_placement_validation.json`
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

Smartphone-specific scenarios should also declare:

- `phone_model`
- `phone_os`
- `phone_to_ear_distance_cm`
- `phone_placement`
- `phone_orientation`
- `speaker_orientation`
- `control_mic_position`
- `experience_mic_position`
- `noise_source_position`
- `room_type`
- `user_posture`
- `allowed_user_controls`
- `fallback_mode`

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
- local phone recordings from target devices
- DEMAND multichannel environmental recordings
- AudioSet-derived environmental classes where licensing and raw audio access allow it
- Microsoft DNS Challenge style speech-plus-noise material for artifact and over-suppression checks

Product-priority targets:

- steady low-frequency HVAC, fan, refrigerator, appliance, traffic, train, airplane, and neighbor-bass noise
- stationary or slowly drifting tonal plus broadband noise
- cases where the phone is within roughly arm's reach and can be positioned between the user and noise source

Do-not-worsen targets:

- speech
- alarms, sirens, doorbells, and safety-relevant transients
- keyboard clicks, dishes, dog barking, and other sharp transient events
- high-frequency hiss and moving-source noise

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
- user-ear reduction at the experience microphone
- phone-mic reduction at the control microphone
- control-mic versus experience-mic disagreement
- post-cancellation residual level
- convergence time to stable reduction

Robustness metrics:

- worst-case scenario reduction
- p10 and p25 reduction
- per-regime floor
- standard deviation across seeds
- sensitivity to secondary-path variation
- sensitivity to latency variation
- sensitivity to phone placement, phone orientation, and user distance
- sensitivity to small user head movement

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
- a human review rubric that can score quietness, comfort, and artifact severity in under a minute
- pairwise A/B playback clips for the best candidate, previous best, and no-cancellation baseline

Mobile product metrics:

- measured input/output latency
- safe speaker output headroom
- battery and thermal notes for longer runs
- calibration success rate
- placement score before and after user nudging
- fallback frequency: how often the app stops ANC, lowers strength, or switches to masking
- safe user-control ranges for strength, focus, quiet-spot retuning, and masking blend

Human evaluation artifacts:

- curated audio clips for top candidates and key failure cases
- a minimal review form or rubric for quietness, comfort, artifactiness, and perceived loudness
- pairwise comparison outputs that let a human choose between candidate, previous best, and no cancellation without reading raw metrics
- playback notes tied to git commit and scenario registry version

## Score Shape

Do not use a single naive average. Use hard gates plus a robust objective.

Candidate gates:

- validation worst case must be greater than or equal to `0 dB`
- experience-mic lower-tail reduction must beat the frozen baseline for supported claims
- no scenario may clip
- output saturation ratio must stay below a fixed threshold
- final weight RMS must stay below a fixed threshold
- no-signal output must decay rather than grow
- per-regime p10 must beat the frozen baseline
- safety-relevant sounds must not be meaningfully suppressed unless the user explicitly selected a mode that allows it
- mobile latency must stay within the validated range for the claimed mode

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
- conservative low-output controller
- masking-only fallback for scenarios where ANC is ineffective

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
- `runs/eval/<timestamp>/mobile_probe.json`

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
- phone model, OS, latency, placement, orientation, and control settings when mobile data is present
- whether the scored reduction was measured at the phone mic or the experience mic
- human-review summary, reviewer notes, and pairwise comparison outcomes when available

## Implementation Phases

### Phase 1: Smartphone scenario registry

Implementation:

- Move hardcoded scenarios out of `tests/optimize_sim.py`.
- Add JSON scenario files under `benchmarks/scenarios/`.
- Add `phone_placement_validation.json` with phone placement, orientation, user distance, control mic, experience mic, room, and noise-source fields.
- Add a small loader with schema validation.

Verification:

- Unit tests for registry loading and invalid scenario rejection.
- Existing `pytest noise-cancelling-app/tests -q`.

Validation:

- Current optimizer results should be reproducible from registry files.
- At least one scenario should express the smartphone validation contract with separate control-mic and experience-mic metadata.

Commit gate:

- Commit after tests pass and old benchmark behavior is preserved.

### Phase 2: Experience-mic and mobile safety metrics

Implementation:

- Add band-limited reduction metrics below 150 Hz, below 300 Hz, below 500 Hz, and full-band.
- Add separate control-mic and experience-mic scoring fields.
- Add output RMS, peak, clipping, saturation ratio, convergence time, weight-growth, and no-signal decay metrics.
- Add mobile-specific metrics for latency budget, safe output headroom, placement score, and fallback decision.

Verification:

- Unit tests for each metric on known signals.
- Full test suite.

Validation:

- Benchmark output should report whether improvement was measured at the phone/control mic or the user/experience mic.
- A scenario that improves only at the phone mic should not pass a product claim gate.

Commit gate:

- Commit after metrics are tested and written to JSON.

### Phase 3: Human review loop

Implementation:

- Add a small curated human-review set built from the top candidate, previous best, and no-cancellation baseline.
- Export short audio snippets and a lightweight playback manifest for each reviewed scenario.
- Add a simple human rubric for quietness, comfort, artifact severity, and whether the candidate is better than the baseline.
- Make the review artifacts part of the run output so a person can inspect the result without reading raw metrics.
- Keep the human-review set separate from train and locked-test tuning data.

Verification:

- Unit tests for manifest generation and review artifact serialization.
- Full test suite.

Validation:

- A human should be able to evaluate a candidate with a small, self-contained bundle of playback clips and notes.
- The review output should make it easy to compare candidate vs previous best vs no cancellation.

Commit gate:

- Commit after the human-review artifacts are generated reliably and the review bundle is reproducible.

### Phase 4: Baselines, gates, and fallback policy

Implementation:

- Add frozen baseline controllers: no cancellation, fixed anti-phase tone, current NLMS, previous robust best, conservative low-output controller, and masking-only fallback.
- Add hard gates for experience-mic lower-tail reduction, clipping, output saturation, instability, no-signal behavior, safety-sound preservation, and validated mobile latency.
- Add fallback policy outputs: keep ANC, lower strength, guide placement, switch to masking, or stop.

Verification:

- Unit tests for baseline comparison math.
- Unit tests for gate pass/fail decisions and fallback selection.
- Full test suite.

Validation:

- Benchmark output should show whether each candidate beats baselines per regime and at the experience mic.
- Failure cases should be classified by cause instead of only reporting a low score.

Commit gate:

- Commit after baseline and gate reports are reproducible.

### Phase 5: DSP engine boundary in Python

Implementation:

- Refactor the Python simulation path behind a clear engine interface for candidate configs, signal blocks, state, metrics, and logs.
- Keep Python as the reference implementation and optimizer authority.
- Define a portable config format that mobile can consume later.
- Avoid committing to C++ until the interface is stable.
- Keep the single-tone MacBook demo as a continuous online tuner with rolling trace output, not as a staged probe-then-final sweep.

Verification:

- Unit tests that old simulations and optimizer outputs still run through the new boundary.
- Full test suite.

Validation:

- Existing best-known configs should produce equivalent benchmark results through the engine boundary.
- Reports should include the engine version and config schema version.
- The tone demo should show adaptation in the same live session and emit a rolling trace of the controller state.

Commit gate:

- Commit after behavior is preserved and the boundary is documented.

### Phase 6: Phone-style hardware probe

Implementation:

- Add `benchmarks/hardware_probe.py` or a CLI mode that can dry-run without hardware and run a repeatable phone-adjacent mic/speaker check when hardware is available.
- Save report, WAVs, config, measured latency, output headroom, placement metadata, selected profile, user-control settings, and fallback decision.
- Support an external experience mic when available.

Verification:

- Dry-run mode without hardware.
- Unit tests for report serialization.
- Full test suite.

Validation:

- Manual run with phone-like placement should produce a report that distinguishes phone/control mic results from experience-mic results.

Commit gate:

- Commit after dry-run passes; hardware artifacts remain untracked unless intentionally curated.

### Phase 7: React Native prototype shell

Implementation:

- Add a `mobile/` prototype with React Native for calibration flow, placement guidance, safe sliders, experiment controls, and report export.
- Expose product controls only: strength, focus, comfort/masking blend, and quiet-spot retuning.
- Keep raw DSP controls behind a debug-only flag.
- Add a native module facade, even if the first version returns mocked probe data.

Verification:

- App builds or typechecks in the chosen mobile toolchain.
- Unit or component tests for calibration-state transitions where practical.
- Repo docs explain how mobile reports map back to benchmark reports.

Validation:

- A mocked calibration flow should produce the same report fields expected by the Python benchmark harness.

Commit gate:

- Commit after the app shell runs locally or the documented build check passes.

### Phase 8: Native realtime audio backend

Implementation:

- Implement native duplex audio behind the mobile module facade.
- Use `AVAudioEngine` or lower-level Core Audio on iOS.
- Use Oboe/AAudio on Android.
- Keep React Native out of the sample-by-sample audio path.
- Log measured latency, buffer size, underruns, clipping, and output headroom.

Verification:

- Platform build checks.
- Native unit tests where available.
- Dry-run or simulator checks for module wiring.

Validation:

- On-device probe should confirm that measured latency and output behavior fit the validated range before any ANC claim is allowed.

Commit gate:

- Commit each platform backend separately after its build/probe check passes.

### Phase 9: Shared DSP core

Implementation:

- Port the stable Python DSP boundary to a shared C++ core only after the mobile/native interface has proven useful.
- Keep Python bindings or golden-vector tests so Python and mobile produce comparable block-level outputs.
- Preserve the Python benchmark as the source of truth for scenario evaluation.

Verification:

- Golden-vector tests comparing Python reference output and shared-core output.
- Full Python test suite.
- Mobile build checks for any platform that consumes the shared core.

Validation:

- A candidate config should produce matching metrics within tolerance in Python and mobile probe logs.

Commit gate:

- Commit after parity tests pass and any known numerical differences are documented.

### Phase 10: Real-noise validation set

Implementation:

- Add local support for loading WAV scenarios.
- Add a small curated `real_validation` set or instructions for fetching external datasets.
- Add local phone recordings and external experience-mic recordings where available.
- Keep large audio out of git unless deliberately approved.

Verification:

- Unit tests with tiny checked-in fixture WAVs.
- Full test suite.

Validation:

- Benchmark can run synthetic validation, phone placement validation, and real validation separately.

Commit gate:

- Commit code and small fixtures only.

### Phase 11: Release-quality gate

Implementation:

- Add a command such as `python benchmarks/run_eval.py --tier release`.
- The release tier runs tests, validation, locked test, report generation, and mobile-probe import checks.
- It exits nonzero if any gate fails.

Verification:

- CI-style local run.

Validation:

- A release candidate can be accepted or rejected by one command.
- Product claims should be generated only from represented validation and locked-test coverage.
- A release candidate should also have a human-review bundle available for quick listening when the run output changes materially.

Commit gate:

- Commit after the release-tier command works from a clean checkout.

## External References

- Kuo and Morgan, ["Active noise control: a tutorial review"](https://doi.org/10.1109/5.763310), Proceedings of the IEEE, 1999. Useful for ANC topology and FxLMS grounding.
- Widrow et al., ["Adaptive Noise Cancelling: Principles and Applications"](https://doi.org/10.1109/PROC.1975.10036), Proceedings of the IEEE, 1975. Useful for adaptive filtering limits and the role of a correlated reference input.
- ITU-R BS.1770, ["Algorithms to measure audio programme loudness and true-peak audio level"](https://www.itu.int/rec/R-REC-BS.1770). Useful for loudness and true-peak style safety metrics.
- DEMAND, [Diverse Environments Multichannel Acoustic Noise Database](https://doi.org/10.5281/zenodo.1227121). Useful for real multichannel environmental validation.
- [AudioSet](https://research.google.com/audioset/index.html), Google Research. Useful as a broad sound-event taxonomy and potential source list for environmental categories.
- Interspeech 2020 Deep Noise Suppression Challenge, ["Datasets, Subjective Testing Framework, and Challenge Results"](https://arxiv.org/abs/2005.13981). Useful for real/synthetic split discipline and subjective evaluation lessons.
- [React Native architecture docs](https://reactnative.dev/architecture/landing-page). Useful for the mobile UX layer and native module boundary.
- Apple [`AVAudioEngine`](https://developer.apple.com/documentation/avfaudio/avaudioengine). Useful for iOS realtime audio prototyping.
- Android [`AAudio`](https://developer.android.com/ndk/guides/audio/aaudio/aaudio) and [Oboe](https://github.com/google/oboe). Useful for Android low-latency realtime audio prototyping.

## Definition of Success

The loop is suitable for "best general-purpose ANC this repo can produce" when:

- the smartphone product validation contract is enforced
- improvement is measured at the user's ear-position experience mic for product claims
- optimization only trains on train scenarios
- validation and locked tests are separate
- real recordings are part of validation
- phone-placement validation covers distance, orientation, speaker direction, room type, and target noise classes
- each result is compared against frozen baselines
- per-regime lower-tail performance is reported
- output safety and artifact gates can fail a candidate
- safe user controls are bounded by the benchmark and cannot force unstable behavior
- fallback behavior is explicit when ANC is weak, unsafe, or physically unrealistic
- the benchmark produces reproducible JSON and human-readable reports
- the benchmark produces reproducible JSON, human-readable reports, and a small human-review playback bundle
- Python remains the offline reference and benchmark authority
- mobile reports can be imported into the benchmark report format
- a mobile or hardware probe confirms that simulator gains do not hide impossible latency, phone-speaker limits, or path assumptions
