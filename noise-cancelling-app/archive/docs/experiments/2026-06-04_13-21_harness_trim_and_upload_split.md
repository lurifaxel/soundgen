# Experiment: Harness trim and upload split

## Status
- `done`
- Start time: 2026-06-04:13-21-00
- End time: 2026-06-04:13-28-19

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 0 min 0 s

## Purpose
Make the phone-measured null sweep faster, quieter, and easier to reason about by separating raw-audio upload validation from the dense candidate sweep.

## Hypothesis
If raw audio is captured only for the key windows and the upload check is run as a separate bounded command, then the sweep will finish faster and with less noisy harness behavior while still preserving replayable artifacts.

## Control
The current JBL/Mac/phone geometry, the deterministic prep flow, and the existing phone telemetry scoring.

## Variable
Raw audio is captured only for baseline, authority, and best-retest windows, while the candidate grid uses telemetry-only scoring. The short upload diagnostic is run separately when phone glue changes.

## Primary Metric
Wall-clock time to finish the sweep and the clarity of the success/failure signal in the report files.

## Stop Condition
Stop after one dry verification of the updated scripts and one bounded upload diagnostic; do not launch a loud full sweep just to test upload plumbing.

## Setup
- Device(s): Mac server + JBL Flip 5 + Android phone
- Signal type: low-frequency sine sweep plus separate mic-only raw upload diagnostic
- Control path: deterministic phone testbed prep, phone heartbeat, and phone server
- Important parameters: shorter sweep defaults, raw capture only on selected windows, upload check as a separate command
- Source settings: JBL Flip 5, `--source-amplitude` default lowered in the sweep script
- Anti-noise settings: MacBook Pro Speakers, reduced default Mac output volume in the sweep script
- Commit hash: `3a54ea2`
- Hardware check: confirm `adb`, the Android dev client, the phone heartbeat, and the Mac audio devices before any loud run

## Setup Command
`./.venv/bin/python scripts/reload_phone_testbed.py --clear-phone-metro-cache`

## Run Command
`./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the upload diagnostic is bounded and separate from the sweep.
4. Verify the sweep no longer blocks on raw-audio upload for every candidate.
5. Run the short upload diagnostic only.

## Expected Failure Mode
The upload diagnostic still misreports success, or the sweep still waits on raw-audio capture for every candidate and remains too long.

## Artifacts
- `runs/phone_raw_audio_upload_check/.../report.json`
- `runs/phone_sine_null_sweep/.../report.json`
- `runs/phone_sine_null_sweep/.../prep/.../phone_raw_audio/*.wav`
- `runs/phone_sine_null_sweep/.../prep/.../phone_raw_audio/*.json`

## Results
The upload diagnostic now returns `ok: true` when it waits for the specific capture ID and reads the nested `mic_meter.raw_audio_capture` status. The report includes the server-returned `wav_path` and `metadata_path`, and the raw files are written under the phone server prep run directory.

## Decision
- `promote`

## Conclusion
The loud sweep no longer needs to be used as an upload test. Raw capture validation is now a bounded, separate command, and the sweep can stay focused on candidate scoring instead of file-visibility timing.

## Next Step
Run the trimmed null sweep when ready, using the upload diagnostic only when the phone app or raw-capture glue changes.

## Notes
This run is intentionally about harness behavior, not algorithm quality.
