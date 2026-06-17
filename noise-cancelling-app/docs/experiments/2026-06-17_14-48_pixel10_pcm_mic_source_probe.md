# Experiment: Pixel 10 PCM mic source probe

## Status
- `completed`
- Start time: 2026-06-17:14-48-52
- End time:   2026-06-17:14-59

Approximate time spent on different stages in the experiment.

- prerequisites: completed
- setup: completed
- smoke run: completed

## Purpose
Check whether the Pixel 10 is better than the LG H870 for PCM mic-source capture.

## Hypothesis
If the Pixel 10 audio stack is healthier, more sources will upload WAVs than the LG H870.

## Control
Use the same release app, repo commit, server path, capture window, and smoke script.

## Variable
The Android phone is Pixel 10 instead of LG H870.

## Primary Metric
Count of Android `MediaRecorder.AudioSource` values that upload non-empty WAV files.

## Stop Condition
Stop after one five-source smoke, or earlier if prerequisites fail.

## Setup
- Device: Pixel 10, serial `63070DLCR002RQ`.
- Android device: `frankel`.
- Android API: `36`.
- Signal type: ambient phone mic PCM capture.
- Control path: `scripts/run_pcm_mic_source_smoke.py`.
- Important parameters: 48 kHz, mono, int16, 0.02 s target capture.
- Source settings: no JBL source tone for the PCM smoke.
- Anti-noise settings: no anti-noise for the PCM smoke.
- Commit hash: `42220fb`.
- Hardware check: verify `adb`, app package, Mac devices, app screen, and heartbeat.

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --restart-phone-server --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/pixel10_pcm_mic_source_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_pcm_mic_source_smoke.py --skip-prep --output-dir runs/pixel10_pcm_mic_source_smoke --reset-phone --timeout-sec 20`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use.
4. Run the smallest meaningful PCM source smoke.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The Pixel 10 behaves like the LG H870 and uploads at most one source capture.

## Artifacts
- `runs/pixel10_pcm_mic_source_prep/20260617-144933_phone_testbed_setup/setup_report.json`
- `runs/pixel10_pcm_mic_source_smoke_voice_communication/20260617T145221Z/report.json`
- `runs/pixel10_pcm_mic_source_prep/20260617-144933_phone_testbed_setup/phone_raw_audio/smoke_voice_communication_pcm_mic_source_smoke_voice_communication.wav`
- `runs/pixel10_pcm_mic_source_prep/20260617-144933_phone_testbed_setup/phone_raw_audio/smoke_voice_communication_pcm_mic_source_smoke_voice_communication.json`

## Results
- `prepare_phone_testbed.py` passed on Pixel 10.
- The Mac output was set to `MacBook Pro Speakers`.
- `adb reverse` passed for ports `8765` and `8081`.
- Phone heartbeat and mic meter checks passed.
- The full five-source run failed on `default`.
- `default` reported `sample_count: 0`.
- `unprocessed` reported `sample_count: 0`.
- `voice_recognition` reported `sample_count: 0`.
- `voice_performance` reported `sample_count: 0`.
- `voice_communication` uploaded `960` samples.
- The uploaded `voice_communication` WAV decoded as all zeros.
- The decoded WAV had `rms=0.00000000` and `peak=0.00000000`.
- Android reported `RECORD_AUDIO` granted for the app.
- AppOps reported `RECORD_AUDIO: allow`.
- Android audio policy reported recording as not silenced.
- Logcat showed repeated native start and stop cycles.
- A hook bug created a new stream object every render.
- `mobile/phone-noise-source/src/pcm_mic_source.js` now memoizes that stream object.
- `npx expo export --platform android` passed after the hook change.
- A follow-up `voice_communication` run still returned zero samples.
- The patched bundle may not have reached the running phone app.
- A clean reload did not change the result.
- The first smoke source still timed out with `sample_count: 0`.

## Decision
- Pixel 10 is not proven better than the LG H870 yet.
- The current result is blocked by the phone PCM capture lifecycle.

## Conclusion
- The Pixel 10 connection and setup path work.
- The capture path did not produce usable phone audio.
- One uploaded file was present, but it was silent.
- Current evidence points at harness behavior, not a Pixel hardware win.

## Next Step
- Fix the native PCM lifecycle or the bundle reload path.
- Rerun the five-source PCM smoke after that.
- Compare phones only after a source uploads usable audio.

## Notes
- The LG H870 release result is the comparison baseline.
