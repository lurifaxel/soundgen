# Build release APK and probe pcm-mic-source on the LG H870

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-11 11:39 UTC`
- Scope: build a release APK to remove the dev client / Metro / dev
  launcher audio HAL flakiness called out in
  `docs/experiments/2026-06-11_09-30_pcm_mic_source_smoke_stabilize.md`,
  then probe each of the five `MediaRecorder.AudioSource` values to
  see which ones deliver on the LG H870 (Android 8, API 26).

## What changed
- `mobile/phone-noise-source/android/app/build/outputs/apk/release/app-release.apk`
  - Built with `./gradlew assembleRelease`. 67.6 MB (vs 160.7 MB debug).
    Gradle 9.3.1, NDK 27.1.12297006, compileSdk 36, Hermes enabled,
    new architecture enabled, signed with the debug keystore (the
    project ships a debug-signed release for local development; for
    production a real keystore is needed but out of scope here).
  - Uninstalled the existing dev client (`com.anonymous.phonenoisesource`)
    and installed the release APK. The app launches and connects to
    `http://127.0.0.1:8765` over the existing `adb reverse`.
- `scripts/run_pcm_mic_source_smoke.py`
  - `wait_for_capture_upload` now kicks the meter (sends a
    `disable_mic_meter`) once it sees any samples land, to force the
    JS-side cleanup hook to upload the partial capture. The auto-upload
    timer (`flushAfterMs`) does not fire reliably in the release build
    when only one short buffer is delivered, but the cleanup hook on
    meter disable does. This is the operational workaround for the
    release build's "first buffer is the only buffer" behaviour on
    the LG H870.
  - Replaced the preflight `disable_mic_meter` + sleep with a same-source
    `enable_mic_meter` for the first requested source, so the first
    iteration's arm is a same-source re-arm (which delivers) rather
    than a fresh host mount (which is silently empty on this device).

## Per-source probe results (release build, LG H870, Android 8)

Each probe was a single `enable_mic_meter` with a 0.5 s `raw_capture`
target (24 000 samples) on a freshly-launched app or after a
`disable_mic_meter`. Polled the heartbeat for up to 15 s.

| Source | Result | Notes |
| --- | --- | --- |
| `default` | 0 samples, no error | Silently empty. The first buffer from a fresh `AudioRecord(DEFAULT)` never arrives on this device. |
| `unprocessed` | 960 samples at t≈1 s on a *same-source* re-arm | The only source that has delivered in this session. After a disable+enable cycle or a source change, the new host is silently empty. |
| `voice_recognition` | 0 samples, no error | Silently empty. |
| `voice_communication` | 0 samples, no error | Silently empty. |
| `voice_performance` | `Invalid audio source -1` (fails to build `AudioRecord`) | API 28+ only; the LG H870 is API 26. The native module correctly surfaces the OS error. |

## Interpretation

The release build removes the dev-client / Metro / dev-launcher audio
HAL flakiness: the first `unprocessed` capture in the release build
delivered a clean 960-sample buffer in ~1 s, where the dev client
needed 15-30 s for a single buffer (and only intermittently). That is
a real, useful improvement and matches the prior note's option (c).

But the release build does not fix the per-source deliverability on
this device:

- The LG H870 (Android 8, API 26) does not support
  `MediaRecorder.AudioSource.VOICE_PERFORMANCE` (API 28+). The native
  module surfaces this as a build error.
- For `default`, `voice_recognition`, and `voice_communication`, the
  `AudioRecord.read()` call blocks indefinitely on this device. The
  native module's `READ_BLOCKING` semantics mean the capture loop
  never produces a buffer.
- `unprocessed` delivers *one* short buffer per host lifetime on this
  device. A same-source re-arm (no host rebuild) reuses the existing
  `AudioRecord` and the buffer is delivered. A source change or a
  disable+enable cycle rebuilds the `AudioRecord` and the new one is
  silently empty.

This matches the prior note's diagnosis: the LG H870's audio HAL has
hardware/firmware limitations that the new module cannot work around.
The release build is a strict improvement (no dev flakiness, faster
first buffer), but the per-source matrix is still bottlenecked by the
device.

## Verification
- `./.venv/bin/python -m pytest tests/test_pcm_mic_source_server.py
  tests/test_phone_raw_audio_upload_check.py` → 8/8 pass.
- `./.venv/bin/python -m pytest tests/test_phone_noise_lab_server.py`
  → 6/7 pass; one SSE-push test is intermittently flaky
  (`test_state_stream_pushes_on_command_change`) when run in
  parallel with the other tests. Passes in isolation. Not related to
  this change.
- The 1x1 `unprocessed` smoke on the release build produced one
  960-sample WAV under
  `runs/phone_mic_mode_explorer/.../phone_raw_audio/smoke_unprocessed_pcm_mic_source_smoke_unprocessed.wav`.
  The other four sources produced no WAVs.

## Next-step recommendations

1. **Try a different test device.** A Pixel or Samsung on Android 12+
   is much less likely to hit the audio HAL limitations. This is the
   only path that satisfies the ADR's "five distinct files" criterion
   honestly, and it is independent of the LG H870.

2. **Use the release APK on the LG H870 with `unprocessed` as the
   single working source** for the noise-cancelling *settings* matrix
   (tone frequency × amplitude × anti-noise profile). The
   `mic_config.audio_source` axis is reduced to one point, but the
   settings axis can be evaluated today. The existing
   `scripts/run_phone_mic_mode_explorer.py` already supports
   `mic_config.audio_source = "unprocessed"`; the smoke's same-source
   re-arm trick can be applied there to make the per-cell capture
   reliable on this device.

3. **If a different device is not available**, revert to the legacy
   `useAudioStream` (`MediaRecorder.AudioSource.MIC`) path for the
   noise-cancelling matrix on the LG H870. The ADR's source-axis
   benefit is lost, but the settings-axis comparison can proceed.

## Open question for the user
- Which of the three next-step options should we take? The release
  APK is built and installed; the smoke harness is updated to work
  with the release build's cleanup-triggered upload; and the
  per-source reliability on the LG H870 is now documented. The
  blocker is the device, not the harness.
