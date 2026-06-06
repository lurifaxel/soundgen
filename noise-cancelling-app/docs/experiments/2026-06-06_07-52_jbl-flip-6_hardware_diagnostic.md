# Experiment: JBL Flip 6 hardware diagnostic

## Status
- `done`
- Start time: 2026-06-06 07:52 UTC
- End time: 2026-06-06 07:54 UTC

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: deterministic phone/Mac prep
- phase 2: quickest phone-visible source and anti-path health check

## Purpose
Verify that the current phone/Mac hardware chain is reachable after the slight geometry change, using `JBL Flip 6` as the source speaker.

## Hypothesis
If the moved hardware is still correctly connected, then the prep step will succeed and the health diagnostic will show both the source path and the Mac anti path are visible at the phone mic.

## Control
- Same phone/Mac prep flow
- Same Mac output device
- Same phone app and server path

## Variable
- The source speaker is now `JBL Flip 6`

## Primary Metric
Prep success plus health diagnostic visibility at the phone mic.

## Stop Condition
Stop after the prep and the shortest health diagnostic complete, then decide whether the hardware chain is usable for the current 180 Hz work.

## Setup
- Device(s): JBL Flip 6 source, MacBook Pro Speakers anti-noise, Android phone as measurement mic
- Signal type: 140 Hz health diagnostic
- Control path: `scripts/run_phone_source_authority.py`
- Important parameters: `--health-diagnostic`, quiet baseline amplitudes, current phone/mic session
- Source settings: JBL Flip 6 at `0.06`
- Anti-noise settings: MacBook Pro Speakers at `0.018`
- Commit hash: pending
- Hardware check: verify the phone app is on the expected screen and the mic heartbeat is live before trusting the diagnostic

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --health-diagnostic --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers" --health-frequency-hz 140 --source-amplitude 0.06 --anti-amplitude 0.018`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The new speaker is not visible or the phone heartbeat is missing, which would block the current hardware setup.

## Artifacts
- `runs/phone_source_authority/.../report.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../health_diagnostic_summary.svg`

## Results
- Prep succeeded: Mac output, `adb reverse`, phone server, Metro, phone launch, mic meter, and heartbeat all came up cleanly.
- Health diagnostic succeeded at `140 Hz`.
- Source resolved to `Huset JBL Flip 6` in the run config.
- `source_visible = true`
- `anti_visible = true`
- `all_have_authority = true`
- Artifact paths:
  - `runs/phone_source_authority/20260606-075319_phone_health_diagnostic/report.json`
  - `runs/phone_source_authority/20260606-075319_phone_health_diagnostic/phone_mic_samples.jsonl`
  - `runs/phone_source_authority/20260606-075319_phone_health_diagnostic/health_diagnostic_summary.svg`

## Decision
- `promote`

## Conclusion
- The hardware chain is live after the slight geometry change.
- The new source speaker is accessible and visible to the phone mic path.

## Next Step
- Re-run the current 180 Hz path with `JBL Flip 6` as the source speaker.

## Notes
This is the quickest diagnostic for confirming the new speaker geometry before any 180 Hz rerun.
