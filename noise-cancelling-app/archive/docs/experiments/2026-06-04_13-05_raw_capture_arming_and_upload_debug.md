# Experiment: Raw capture arming and upload debug

## Status
- `done`
- Start time: 2026-06-04:13-05-00
- End time: 2026-06-04:13-10-59

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 0 min 0 s

## Purpose
Make the phone raw-capture path deterministic and observable so we can debug upload failures without running a full ANC sweep.

## Hypothesis
If the phone app remounts the mic meter on raw-capture commands and logs the capture lifecycle explicitly, then the heartbeat will show an armed raw capture and the upload diagnostic will produce WAV/JSON artifacts.

## Control
Phone heartbeat, mic meter, server URL, and the existing bounded diagnostic flow.

## Variable
Fresh raw-capture remount/logging on the phone app plus a diagnostic that waits for an armed heartbeat before upload.

## Primary Metric
`raw_audio_capture.uploaded == true` in heartbeat and the presence of `phone_raw_audio/*.wav` and `*.json` artifacts.

## Stop Condition
Stop after one bounded raw-upload diagnostic. If the phone never reports `raw_audio_capture.armed == true`, abandon the upload path as still broken and inspect the phone logs before trying anything larger.

## Setup
- Device(s): Mac server + Android phone
- Signal type: no playback; mic-only upload diagnostic
- Control path: `adb reverse`, phone server, Expo dev client
- Important parameters: `capture_sec=0.1`, `wait_sec=20.0`
- Source settings: none for this diagnostic
- Anti-noise settings: none for this diagnostic
- Commit hash: `906193e`
- Hardware check: confirm the phone is connected over `adb`, the Expo client is foregrounded, and the phone heartbeat is fresh before the diagnostic posts a raw-capture command.

## Setup Command
`./.venv/bin/python scripts/reload_phone_testbed.py --clear-phone-metro-cache`

## Run Command
`./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the phone heartbeat is fresh after the reload wrapper.
4. Run the small upload diagnostic only.
5. Inspect the phone logs if the heartbeat never reports an armed capture.

## Expected Failure Mode
The phone receives the mic-meter command but never reports an armed raw capture, or it reports armed but never uploads the WAV/JSON pair.

## Artifacts
- `runs/phone_raw_audio_upload_check/.../report.json`
- `runs/phone_raw_audio_upload_check/.../prep/.../setup_report.json`
- `runs/phone_testbed_setup/.../phone_metro.log`
- `runs/phone_testbed_setup/.../phone_server.log`

## Results
The raw-capture branch now arms and uploads on the phone. The log now shows the raw-capture config being received instead of being incorrectly cleared, and the short upload diagnostic produced WAV/JSON artifacts under `runs/phone_sine_null_sweep/.../phone_raw_audio/`.

The remaining rough edge is only diagnostic bookkeeping: `armed_seen` can stay false because the capture can upload before the heartbeat poll observes the armed window. The phone-side capture path itself is working.

## Decision
- `promote`

## Conclusion
The failure was a double-normalization bug in the phone app. After removing that, raw capture arms and uploads without needing a full sweep.

## Next Step
Move back to algorithm work, and keep this short upload diagnostic as a fast sanity check when the phone code changes.

## Notes
Keep this separate from any full ANC sweep; the point is to make the raw-audio branch observable first.
