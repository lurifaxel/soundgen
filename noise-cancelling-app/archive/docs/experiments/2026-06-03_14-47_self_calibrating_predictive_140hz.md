# Experiment: Self-calibrating predictive 140 Hz hold

## Status
- `aborted`
- Start time: 2026-06-03:14-47-00
- End time: 2026-06-03:14-52-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending
- phase 2: pending

## Purpose
Verify that the predictive quiet-spot path self-calibrates internally before the hold begins, without needing an external authority report.

## Hypothesis
If the predictive run performs its own authority calibration before the hold, then the seeded 140 Hz candidate will be at least as good as the manually seeded path and the run artifacts will show the calibration provenance.

## Control
Current JBL / Mac / Android setup, same 140 Hz tone, same hardware prep, same wrapper flow.

## Variable
The predictive run performs its calibration-seed step internally instead of taking an external authority report.

## Primary Metric
Final tone reduction during the predictive hold, plus whether the run artifacts include the internal calibration seed.

## Stop Condition
Stop after one bounded run. If the internal calibration fails or produces no usable seed, record that and do not retry in this experiment.

## Setup
- Device(s): MacBook Pro speakers, JBL Flip 5, Android phone mic
- Signal type: 140 Hz tone
- Control path: self-calibrating predictive quiet-spot run
- Important parameters: `--final-hold-predictive-track`, `--source-frequency-hz 140`, `--source-amplitude 0.16`
- Source settings: JBL Flip 5 source, exact physical/device volume to be recorded by prep, `--source-amplitude 0.16`
- Anti-noise settings: MacBook Pro Speakers, Mac system volume 100, anti-noise amplitude chosen by the predictive search
- Commit hash: `0d2f734`
- Hardware check: verify Mac output routing, Mac volume, JBL output, phone heartbeat, and phone mic meter before the run

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 -- ./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --search-frequencies-hz 140 --search-mode spsa --search-amplitudes 0.07,0.09,0.11 --search-phases-deg 240,250,260,270 --spsa-rounds 2 --baseline-sec 1.0 --score-sec 1.0 --confirmation-candidates 1 --confirmation-repeats 1 --confirmation-score-sec 1.0 --final-hold-sec 2.0 --final-hold-predictive-track --final-hold-predictive-horizon-sec 0.25 --final-hold-predictive-amplitude-step 0.004 --interleave-control`

## Run Command
Same as setup command.

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The internal calibration fails to produce a usable authority seed or the predictive tracker still fails to beat the control.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_quiet_spot_search/.../report.json`
- `runs/.../phone_experiment_summary.json`

## Results
- The first wrapper attempt failed before the wrapped experiment command could run because the command prefix was malformed.
- The bounded rerun was interrupted before completion.
- The immediate calibration issue was that the source and anti levels were being treated as fixed defaults instead of being self-selected from a quieter source-visibility sweep.

## Decision
- `discard`

## Conclusion
- This run did not produce a predictive-result datapoint. It did surface the need for a quieter, upward source-visibility calibration before authority seeding and predictive tracking.

## Next Step
Calibrate the source level upward from silence, then rerun the self-calibrating predictive experiment once the source is visible but not blaring.

## Notes
This run is intended to prove the predictive path now includes its own calibration step by default.
