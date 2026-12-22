# Experiment: Harness Trim and Raw Upload Diagnostic

## Status
- `running`
- Start time: 2026-06-04 12:24:54 UTC
- End time:   pending

## Purpose
Shorten the sweep defaults and verify the phone raw-audio upload path with a separate bounded diagnostic instead of using the full sweep as an upload test.

## Hypothesis
If the full null sweep uses shorter, quieter defaults and raw-audio upload is tested in its own small command, then the harness will be faster, less loud, and easier to debug because phone-audio failures are isolated from algorithm sweeps.

## Control
Same phone/Mac hardware path, same deterministic prep, same phone measurement-only role, and the same upload endpoint.

## Variable
Sweep defaults are trimmed, and the raw-audio upload is exercised by a dedicated upload-check script.

## Primary Metric
Whether the upload-check command produces a WAV + JSON artifact from the phone without needing a full sweep.

## Stop Condition
Stop after one upload-only diagnostic and a syntax check, then decide whether any remaining phone-audio bug needs a targeted fix.

## Setup
- Device(s): JBL Flip 5, MacBook Pro Speakers, Android phone as measurement mic
- Signal type: bounded raw mic capture for upload verification
- Control path: deterministic prep plus phone-heartbeat and upload endpoint
- Important parameters: `--capture-sec 0.5`, short wait timeout, reduced sweep defaults
- Source settings: sweep source amplitude trimmed to `0.05` for the default null-sweep path
- Anti-noise settings: Mac output volume trimmed to `80` for the default null-sweep path
- Commit hash: working tree
- Hardware check: verify the phone heartbeat is healthy and the phone app is on the expected screen before running the upload check

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the phone heartbeat and raw-capture status path.
4. Run the upload-only diagnostic.
5. Record the artifact paths and whether the upload completed without a full sweep.

## Expected Failure Mode
The phone heartbeat works but the raw-audio upload still never reaches the Mac server, which would confirm the remaining bug is isolated to the upload branch.

## Artifacts
- `runs/phone_raw_audio_upload_check/.../report.json`
- `runs/phone_raw_audio_upload_check/.../prep/.../setup_report.json`
- `runs/phone_raw_audio_upload_check/.../phone_raw_audio/*.wav`
- `runs/phone_raw_audio_upload_check/.../phone_raw_audio/*.json`

## Results
The upload diagnostic is still failing, but the failure is now sharper: the Mac-side prep and clean Metro reload succeed, while the phone heartbeat remains stale and the raw-capture branch never becomes visible on the heartbeat. That means the remaining issue is not the loud sweep itself; it is the phone app not re-entering a live state after reload.

## Decision
- `tune`

## Conclusion
The shorter, quieter sweep defaults are in place, and the upload check is separate from the loud sweep. The actual blocker is still phone-side liveliness, so the next step is to fix the heartbeat/re-entry path rather than spending more time on the full null sweep.

## Next Step
Fix the phone heartbeat freshness problem, rerun the short upload-only diagnostic, and only then return to the null sweep.

## Notes
This note intentionally separates raw-audio verification from the null-sweep so the harness stays bounded and predictable.
