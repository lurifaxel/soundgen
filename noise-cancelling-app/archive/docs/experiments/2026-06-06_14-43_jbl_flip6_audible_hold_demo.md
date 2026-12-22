# Experiment: JBL Flip 6 audible hold demo

## Status
- `failed`
- Start time: 2026-06-06:14-43-00
- End time:   2026-06-06:14-47-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- prep: pending
- prep: 4 min 0 s
- demo run: 3 min 0 s

## Purpose
Show the current 180 Hz hold behavior audibly in the room by the phone.

## Hypothesis
If the current `JBL Flip 6` hold path is replayed with the prepared phone testbed, then the room should audibly show the hold behavior and the report should stay positive, because the tuned hold path already passed the 5 s validation.

## Control
Keep the `JBL Flip 6` / MacBook / phone geometry fixed.

## Variable
Run the current 180 Hz predictive hold path as a live demo.

## Primary Metric
Audible live hold with a positive `report.json` reduction score.

## Stop Condition
Stop after one bounded demo run, or if the prep/heartbeat/diagnostic fails.

## Setup
- Device(s): `JBL Flip 6`, MacBook, Android phone
- Signal type: `180 Hz`
- Control path: predictive hold on the phone/Mac demo chain
- Important parameters: current thresholded hold defaults
- Source settings: `JBL Flip 6`; Mac output level set by prep to a known audible level
- Anti-noise settings: MacBook speakers; anti amplitude from the current hold defaults
- Commit hash: `8f112012deaeab593ab72835145b60e47dd614d4`
- Hardware check: verify the phone heartbeat, `adb reverse`, and the current speaker chain before the demo

## Setup Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_phone_experiment.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers" -- ./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The hold is not audible in the room, or the phone/Mac chain fails preflight.

## Artifacts
- `runs/phone_predictive_180hz/.../config.json`
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`

## Results
The wrapper prepared the phone testbed and recovered after one visibility-gate retry in the diagnostic. The predictive hold run completed, but the hold gate failed.

- `success_gate.ok = false`
- `success_gate.reduction_db = -2.3701774340514703`
- `success_gate.tone_reduction_db = -2.3701774340514703`
- `success_gate.duration_sec = 30`
- `success_10db_for_10s = false`
- Final run report: `runs/phone_predictive_180hz/20260606-144532_phone_quiet_spot_search/report.json`

## Decision
`discard`

## Conclusion
The bounded demo did not produce a positive audible hold. The setup was live, but the current tracker path was not stable enough for a room demo.

## Next Step
Try a simpler confirmation playback or rerun with a fixed confirmed candidate instead of the full tracker.

## Notes
Use the `JBL Flip 6` name everywhere, not the older JBL name.
