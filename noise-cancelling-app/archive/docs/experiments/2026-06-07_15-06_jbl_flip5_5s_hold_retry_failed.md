# Experiment: JBL Flip 5 5 s hold retry

## Status
- `completed`
- Start time: 2026-06-07 15:06 UTC
- End time: 2026-06-07 15:08 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: device resolution failure
- phase 2: prep and diagnostic retry

## Purpose
Retry the 180 Hz 5 dB for 5 s hold using the calibrated diagnostic path.

## Hypothesis
If the JBL Flip 5 remains visible to PortAudio, then the calibrated diagnostic should still lead into the 5 s hold.

## Control
Same JBL Flip 5, MacBook Pro Speakers, phone app, and 180 Hz hold path.

## Variable
Run the calibrated wrapper path and then the 180 Hz live hold.

## Primary Metric
`reduction_db` from the final 5 s hold.

## Stop Condition
Stop if the source device cannot be resolved.

## Setup
- Device(s): JBL Flip 5 source, MacBook Pro Speakers anti-noise, phone mic
- Signal type: 180 Hz quiet-spot hold
- Control path: phone/Mac demo path with `adb reverse` and phone heartbeat
- Important parameters: `--final-hold-sec 5.0`, `--required-success-sec 5.0`
- Source settings: calibrated source visibility and calibrated anti floor from the health diagnostic
- Anti-noise settings: tracker seed plus hold-time amplitude updates
- Commit hash: `ad747f8`

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The source device is not visible to PortAudio.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_predictive_180hz/.../report.json`

## Results
The first attempt failed before prep finished.

- `RuntimeError: could not resolve source output device 'JBL Flip 5'`
- PortAudio did not return an exact or substring match for the JBL source device.

The retry got through prep and the diagnostic, but it still did not reach a fresh hold result.

- Prep succeeded.
- The health diagnostic used the cached source amplitude `0.06`.
- The diagnostic still failed the source visibility gate and bumped source amplitude to `0.14`.
- The final wrapper report reused a stale quiet-spot report, so no fresh hold reduction was recorded.
- Wrapper summary:
  - `ok=False`
  - `final_tone_reduction_db=missing(missing final control capture)`
  - `best_tone_reduction_db=0.8834392694253381`
- Artifact paths:
  - `runs/phone_testbed_setup/20260607-150627_phone_testbed_setup/setup_report.json`
  - `runs/phone_source_authority/20260607-150636_phone_health_diagnostic/report.json`
  - `runs/phone_quiet_spot_search/20260607-150627_phone_experiment_summary.json`

## Decision
Abort this attempt and wait for source device visibility to return.

## Conclusion
The calibrated diagnostic path helped the anti side, but the source side still needs visibility.
The blocker is still external device visibility, not the hold algorithm.

## Next Step
Reconnect or re-expose the JBL speaker to PortAudio, then rerun the 5 s hold.
