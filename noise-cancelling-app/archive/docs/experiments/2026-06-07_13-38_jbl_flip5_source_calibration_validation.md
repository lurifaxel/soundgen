# Experiment: JBL Flip 5 source-calibration validation

## Status
- `aborted`
- Start time: 2026-06-07 13:38 UTC
- End time: 2026-06-07 13:57 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending
- phase 2: pending

## Purpose
Check whether the quiet-spot live path is still underdriven because source calibration was previously suppressed.

## Hypothesis
If source calibration runs before the 180 Hz hold, then the anti-noise will be less faint and the raw-tone reduction will improve, because the live seed will be scaled from the actual visible source level.

## Control
Same JBL Flip 5, MacBook Pro Speakers, phone app, 180 Hz objective, and bounded 5 s hold.

## Variable
Source calibration is enabled again through the wrapper path.

## Primary Metric
`reduction_db` from the final 5 s hold.

## Stop Condition
Stop after one bounded live attempt. If the run still fails, record the failure mode and keep tuning software first.

## Setup
- Device(s): JBL Flip 5 and MacBook Pro Speakers
- Signal type: 180 Hz quiet-spot hold
- Control path: phone/Mac demo path with `adb reverse` and phone heartbeat
- Important parameters: `--final-hold-sec 5.0`, `--required-success-sec 5.0`
- Source settings: JBL Flip 5, source calibration sweep amplitudes `0.00,0.01,0.02,0.04,0.06,0.08`, default source level `--source-amplitude 0.04`
- If the run self-calibrates source visibility, record the calibration sweep amplitudes, the chosen source amplitude, and the calibration report path.
- Anti-noise settings: MacBook Pro Speakers, Mac system volume 100, anti-noise sweep range `0.03,0.06,0.09,0.12,0.18,0.24,0.30`
- Commit hash: `9fea8c6`
- Hardware check: `sounddevice` can see `JBL Flip 5` again, and the prep path still routes the Mac output and phone heartbeat correctly.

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
The source calibration still fails to clear the visibility gate, or the hold remains faint and unstable.

## Artifacts
- `runs/phone_testbed_setup/.../setup_report.json`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../phone_noise_lab_summary.svg`

## Results
The live source-visibility sweep was too loud to keep running in-room.
The attempt was aborted before a useful calibration result was established.

## Decision
Do not use the interactive wrapper to run the loud source sweep by default.
Use cached source-visibility reports first, and keep the standalone sweep manual.

## Conclusion
The loud sweep is not an acceptable interactive calibration path.

## Next Step
Use cached source-visibility calibration in the wrappers and keep tuning the anti-noise magnitude separately.

## Notes
The previous live path had source calibration suppressed by the wrapper. That is now removed.
The source calibration path is now cache-first in the wrappers.
