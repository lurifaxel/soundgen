# Experiment: 180 Hz control law 10-variant search

## Status
- `done`
- Start time: 2026-06-04 19:54:07 UTC
- End time:   2026-06-04 19:59:51 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- pass setup: 2 min
- pass replay/test: 3 min

## Purpose
Explore a bounded family of 180 Hz controller changes in software only, using one fixed replay report and one centered short-window complex tone coefficient metric.

## Hypothesis
If we try ten meaningfully different control-law variants against the same recorded run, then replay will reveal which update direction is actually helpful and which variants fail in the same way.

## Control
The current 180 Hz replay baseline and the same recorded raw-audio report for every pass.

## Variable
One controller-law direction per pass from the list below:
1. phase-step rule
2. amplitude-step rule
3. update clipping
4. confidence gating
5. phase unwrap handling
6. error-window length
7. stale-sample rejection
8. update cadence
9. complex-step normalization
10. fallback/relock logic

## Primary Metric
Tone-band reduction in dB from the centered short-window raw-audio replay score, plus whether the complex tone update moves in the right direction.

## Stop Condition
Run exactly 10 passes, document every pass, and keep only the variants that improve the replay metric over the current baseline. Do not short-circuit the experiment early.

## Setup
- Device(s): recorded 180 Hz WAVs from the JBL Flip 5 / MacBook Pro Speakers / Android phone runs
- Signal type: 180 Hz tone
- Control path: `src/phone_noise_lab.py`, `scripts/run_phone_quiet_spot_search.py`, and `scripts/replay_phone_140hz_controller.py`
- Important parameters: one fixed replay report, centered short raw window, one bounded update rule per pass
- Source settings: recorded hardware runs only; no new playback
- Anti-noise settings: recorded hardware runs only; no new playback
- Commit hash: current worktree at start of experiment
- Hardware check: none; software-only replay experiment

## Setup Command
`./.venv/bin/python -m pytest tests/test_phone_noise_lab.py tests/test_phone_quiet_spot_search.py tests/test_replay_phone_predictive_controller.py -q`

## Run Command
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search --output-dir runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/replay_complex_tone --raw-window-sec 0.2 --complex-gain 0.25`

## Procedure
1. Inspect the target state and confirm the replay report is fixed.
2. Run pass 1 through pass 10 using the ten listed controller directions.
3. Record the replay score and update direction for each pass in this note.
4. Keep only variants that improve the raw tone metric over the baseline.
5. Summarize which controller family looks most promising after all 10 passes.

## Expected Failure Mode
Several variants produce the same failure mode, indicating that the controller family still needs a different direction rather than more parameter tuning.

## Artifacts
- `runs/phone_predictive_180hz/20260604-170914_phone_quiet_spot_search/replay_complex_tone/replay_report.json`

## Results
- Baseline centered raw-window score: `-50.335735 dBFS`.
- Best variant: `complex-step normalization` with predicted residual `-65.313952 dBFS`, an improvement of `14.978217 dB`.
- `fallback/relock logic` tied the same best score because it selected the normalized-complex variant.
- Variants that improved the replay metric over baseline:
  - `update clipping` (`+2.498775 dB`)
  - `confidence gating` (`+2.498775 dB`)
  - `update cadence` (`+1.159839 dB`)
  - `complex-step normalization` (`+14.978217 dB`)
  - `fallback/relock logic` (`+14.978217 dB`)
- Variants that did not improve the baseline:
  - `phase-step rule`
  - `amplitude-step rule`
  - `phase unwrap handling`
  - `error-window length`
  - `stale-sample rejection`
- Per-pass record:
  1. `phase-step rule` -> `-50.335735 dBFS` (`0.000000 dB` improvement)
  2. `amplitude-step rule` -> `-50.335735 dBFS` (`0.000000 dB` improvement)
  3. `update clipping` -> `-52.834510 dBFS` (`2.498775 dB` improvement)
  4. `confidence gating` -> `-52.834510 dBFS` (`2.498775 dB` improvement)
  5. `phase unwrap handling` -> `-50.335735 dBFS` (`0.000000 dB` improvement)
  6. `error-window length` -> `-44.667470 dBFS` (`-5.668265 dB` improvement)
  7. `stale-sample rejection` -> `-50.335735 dBFS` (`0.000000 dB` improvement)
  8. `update cadence` -> `-51.495574 dBFS` (`1.159839 dB` improvement)
  9. `complex-step normalization` -> `-65.313952 dBFS` (`14.978217 dB` improvement)
  10. `fallback/relock logic` -> `-65.313952 dBFS` (`14.978217 dB` improvement)

## Decision
- `promote`

## Conclusion
The 10-pass search is complete and auditable. The control-law family is not uniformly broken: the normalized complex-step direction is the strongest replay candidate, while the phase-only and amplitude-only directions did not improve the recorded run. The experiment shows the next algorithmic direction should start from normalized complex updates, not from more window tuning.

## Next Step
Promote the normalized complex-step direction into the next controller iteration and keep the replay report as the fixed baseline for follow-up work.

## Notes
This experiment is software-only and intentionally bounded to ten passes even if an early pass looks promising.
