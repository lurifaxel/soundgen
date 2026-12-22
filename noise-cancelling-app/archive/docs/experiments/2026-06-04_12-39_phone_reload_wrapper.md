# Experiment: Phone Reload Wrapper

## Status
- `done`
- Start time: 2026-06-04 12:39:08 UTC
- End time: 2026-06-04 12:46:08 UTC

## Purpose
Create a deterministic command that reloads the phone React Native app with the supported Node version and a clean Metro cache so JS changes are picked up predictably.

## Hypothesis
If Metro is always started under `nvm use` and the reload path can clear the cache on demand, then phone-side code changes will stop depending on stale bundles and the reload flow will become repeatable.

## Control
Same Android device, same phone app, same `adb reverse` path, and the same prep command family.

## Variable
Whether Metro is reloaded with a clean cache before the deterministic phone prep step.

## Primary Metric
The phone app lands on the updated JS bundle without manual Metro fiddling.

## Stop Condition
Stop after one clean reload verification and one bounded phone upload diagnostic, then decide whether the reload wrapper is the default phone-code-change path.

## Setup
- Device(s): Android phone, Mac host
- Signal type: none for the reload step itself; bounded raw-capture upload diagnostic afterward
- Control path: `scripts/reload_phone_testbed.py` plus `scripts/run_phone_raw_audio_upload_check.py`
- Important parameters: `nvm use`, clean Metro cache, deterministic prep, heartbeat verification
- Source settings: unchanged from the existing phone prep path
- Anti-noise settings: unchanged from the existing phone prep path
- Commit hash: working tree
- Hardware check: verify the phone is still on the expected screen and the Metro health endpoint comes up after reload

## Setup Command
`./.venv/bin/python scripts/reload_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_raw_audio_upload_check.py`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Reload Metro under the supported Node version with a clean cache.
4. Run the deterministic phone prep and verify heartbeat.
5. Run the short upload diagnostic.

## Expected Failure Mode
Metro still starts under the wrong Node version or the phone continues to use a stale bundle, leaving raw-capture status absent.

## Artifacts
- `runs/phone_raw_audio_upload_check/.../report.json`
- `runs/phone_raw_audio_upload_check/.../prep/.../setup_report.json`
- `runs/phone_raw_audio_upload_check/.../prep/.../phone_metro.log`

## Results
Metro now starts under `nvm use` with a clean cache, and the reload wrapper forces the phone prep through that path. The wrapper itself is deterministic, but the phone heartbeat stayed stale at `2026-06-04T12:24:48Z`, so the app is not actually re-emitting live heartbeat updates after reload.

## Decision
- `tune`

## Conclusion
The reload command is in place and repeatable, but the phone-side bundle is still not proving live health after reload. The remaining blocker is not Metro startup; it is getting the phone app to emit a fresh heartbeat so the upload diagnostic can trust that the updated JS is really running.

## Next Step
Fix the phone-side live heartbeat / app re-entry path, then rerun the upload diagnostic against a fresh heartbeat before returning to any full sweep.

## Notes
The wrapper is intended to be the default re-entry point after editing `mobile/phone-noise-source/App.js`.
