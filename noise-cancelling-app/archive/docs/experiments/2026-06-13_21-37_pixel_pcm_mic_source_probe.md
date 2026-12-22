# Experiment: Pixel PCM mic source probe

## Status
- `blocked`
- Start time: 2026-06-13:21-37-47
- End time:   2026-06-17:14-41-34

Approximate time spent on different stages in the experiment.

- diagnostics: about 5 min
- smoke run: not started

## Purpose
Check whether the connected Pixel phone is better than the LG H870 for mic-source capture.

## Hypothesis
If the Pixel has a healthier Android audio stack, more sources will upload WAVs than the LG H870.

## Control
Use the same repo commit, server path, capture window, and PCM source smoke script.

## Variable
The Android phone changes from the LG H870 to the connected Pixel-class phone.

## Primary Metric
Count of Android `MediaRecorder.AudioSource` values that upload non-empty WAV files.

## Stop Condition
Stop after one five-source smoke, or earlier if prerequisites fail.

## Setup
- Device: Pixel 10 was connected on 2026-06-13.
- Current device on 2026-06-17: LG-H870, Android API 26.
- Signal type: ambient phone mic PCM capture.
- Control path: `scripts/run_pcm_mic_source_smoke.py`.
- Important parameters: 48 kHz, mono, int16, 0.02 s target capture.
- Source settings: no JBL source tone for this smoke.
- Anti-noise settings: no anti-noise for this smoke.
- Commit hash: `285ec50`.
- Hardware check: verify `adb`, attached device, app screen, and heartbeat.

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py --server-url http://127.0.0.1:8765 --public-base-url http://127.0.0.1:8765 --run-dir runs/pixel_pcm_mic_source_prep --mac-output "MacBook Pro Speakers"`

## Run Command
`./.venv/bin/python scripts/run_pcm_mic_source_smoke.py --output-dir runs/pixel_pcm_mic_source_smoke --reset-phone --timeout-sec 20`

## Procedure
1. Inspect the target device state.
2. Create or update this note.
3. Verify the actual hardware in use.
4. Run the smallest meaningful PCM source smoke.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The Pixel behaves like the LG H870 and uploads at most one short source capture.

## Artifacts
- `runs/pixel_pcm_mic_source_prep/.../setup_report.json`
- `runs/pixel_pcm_mic_source_smoke/.../report.json`

## Results
- The Pixel 10 was verified on 2026-06-13.
- The installed app was old, so the release APK reinstall started.
- The turn was interrupted during that install.
- On 2026-06-17, the Pixel 10 was no longer connected.
- ADB currently sees only `LGH8706faf5147`, model `LG-H870`.
- Mac audio devices are visible, including `JBL Flip 5`.
- `prepare_phone_testbed.py` passed on the LG H870.
- Phone server, Metro, adb reverse, app foreground, heartbeat, and mic meter all passed.
- Setup artifact: `runs/status_phone_testbed_check/20260617-144105_phone_testbed_setup/setup_report.json`.

## Decision
- `repeat`

## Conclusion
No Pixel sound comparison was completed.

The currently connected LG path works at the testbed-preflight level.

This does not prove the LG PCM source smoke is good.
Prior notes still show the LG audio HAL is the PCM-source blocker.

## Next Step
Reconnect the Pixel 10 and rerun the five-source PCM smoke.

## Notes
- The LG H870 release result is the comparison baseline.
- Do not treat the Pixel as tested from this aborted run.
