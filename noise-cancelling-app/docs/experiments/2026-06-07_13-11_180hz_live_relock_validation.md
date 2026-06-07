# Experiment: 180 Hz live relock validation

## Status
- `failed`
- Start time: 2026-06-07:13-11-00
- End time:   2026-06-07:13-12-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 1 min 0 s

## Purpose
Check whether the current tracker relock path helps on fresh hardware telemetry.

## Hypothesis
If the tracker relocks to the best seen candidate when tone magnitude worsens, then the live 5 second hold will drift less and hold reduction better than the stale replay suggested.

## Control
The current `180 Hz` predictor and `JBL Flip 6` geometry stay fixed.

## Variable
The live run uses the latest best-candidate relock tracker path.

## Primary Metric
Final 5 second raw-tone reduction versus source-only control.

## Stop Condition
Stop after one bounded live validation run.

## Setup
- Device(s): `JBL Flip 6`, MacBook, phone
- Signal type: live `180 Hz`
- Control path: `scripts/run_phone_predictive_180hz.py`
- Important parameters: `--final-hold-sec 5`, `--run-health-diagnostic`, `--skip-prepare`
- Source settings: `JBL Flip 6`, generated source amplitude default
- Anti-noise settings: `MacBook Pro Speakers`, default anti path
- Commit hash: `4edb2eb`
- Hardware check: verify the phone heartbeat, adb reverse, and phone server before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_predictive_180hz.py --source-output-device "JBL Flip 6" --anti-output-device "MacBook Pro Speakers" --run-health-diagnostic --skip-prepare`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Run the deterministic phone/Mac prep.
4. Run the shortest live `5 s` validation with the current tracker path.
5. Stop after the first bounded result.

## Expected Failure Mode
The live hold still drifts or freezes and does not produce a positive 5 second reduction.

## Artifacts
- `runs/phone_predictive_180hz/.../report.json`
- `runs/phone_predictive_180hz/.../phone_mic_samples.jsonl`
- `runs/phone_predictive_180hz/.../phone_noise_lab_summary.svg`

## Results
- Prep succeeded.
- The live predictor failed before the hold started.
- PortAudio could not resolve `JBL Flip 6`.
- `sounddevice` only saw `BlackHole 2ch`, `MacBook Pro Speakers`, `Microsoft Teams Audio`, and `NoMachine` adapters.
- The run exited during health diagnostics.

## Decision
- `discard`

## Conclusion
The current machine cannot see the JBL source through PortAudio.

## Next Step
Reconnect or otherwise expose the JBL source to `sounddevice`, then retry the live hold.

## Notes
This run is meant to falsify the stale replay result on fresh telemetry.
