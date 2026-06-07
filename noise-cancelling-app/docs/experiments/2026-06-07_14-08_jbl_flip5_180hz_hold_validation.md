# Experiment: JBL Flip 5 180 Hz hold validation

## Status
- `running`
- Start time: 2026-06-07 14:08 UTC
- End time:

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending
- phase 2: pending

## Purpose
Check whether the cache-first wrapper and current tracker can still achieve the 180 Hz 5 dB for 5 s hold on the JBL Flip 5 setup.

## Hypothesis
If the wrappers reuse cached source visibility and the tracker updates amplitude and phase normally, then the 5 s hold will still reach the target reduction without a loud source sweep.

## Control
Same JBL Flip 5, MacBook Pro Speakers, phone app, and 180 Hz hold path.

## Variable
Run the current cache-first wrapper path and then the 180 Hz live hold.

## Primary Metric
`reduction_db` from the final 5 s hold.

## Stop Condition
Stop after one bounded live attempt. If it fails, record the failure mode and keep tuning software first.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic
- Signal type: 180 Hz quiet-spot hold
- Control path: phone/Mac demo path with `adb reverse` and phone heartbeat
- Important parameters: `--final-hold-sec 5.0`, `--required-success-sec 5.0`
- Source settings: JBL Flip 5, source amplitude should come from cached source visibility if available, otherwise the wrapper default `0.06`
- If the run self-calibrates source visibility, record the calibration report path and chosen source amplitude
- Anti-noise settings: MacBook Pro Speakers, anti-noise amplitude starts from the tracker seed and adapts during the hold
- Commit hash: `c0a8251`
- Hardware check: `sounddevice` can see `JBL Flip 5` again, and the phone path is connected through the prep command

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The tracker still drifts, freezes, or loses amplitude balance before the 5 s window completes.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../phone_noise_lab_summary.svg`

## Results
Pending.

## Decision
Pending.

## Conclusion
Pending.

## Next Step
Run the bounded live validation and update this note with the actual outcome and artifact paths.

## Notes
The source sweep is now cache-first in the wrappers, so the interactive run should stay much quieter.
