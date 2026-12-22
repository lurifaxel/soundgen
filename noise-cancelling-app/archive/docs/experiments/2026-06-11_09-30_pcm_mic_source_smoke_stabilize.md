# Stabilize the PCM mic source integration smoke

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-11 09:30 UTC`
- Scope: get the 1x5x1 on-device smoke for the new `expo-pcm-mic-source`
  module (`docs/adrs/0001-android-mic-source-native-module.md`) passing on
  the LG H870 dev client, so the noise-cancelling matrix can rank the five
  `MediaRecorder.AudioSource` values honestly.

## What changed
- `scripts/run_pcm_mic_source_smoke.py`
  - Added `--sources` to override the loop's source list (defaults to the
    full 5). Used to skip `default` on devices where it is silently empty
    while still running the other four.
  - Added `--reset-phone` to force-stop + relaunch the phone app and
    block on app readiness (screen, connected, primed, fresh heartbeat)
    before the loop. On the LG H870 the native `AudioRecord` for a given
    `MediaRecorder` source only delivers a single short buffer per host
    lifetime, so re-arming the `raw_capture` config does not restart the
    host — a full relaunch is the only reliable way to get a fresh
    `AudioRecord` for the next source.
  - Added `--reset-between-sources` to relaunch between every source.
    Costs ~10 s per source; the only configuration that has produced
    multiple captures per run on this device today.
  - Bumped the default `--timeout-sec` from 30 s to 60 s. On this device
    the first buffer from a freshly-built `AudioRecord` can take up to
    ~30 s to arrive; 30 s was too tight.
  - Replaced the pre-loop `time.sleep(2.0)` with an explicit
    `disable_mic_meter` + 3 s sleep. Without it the prep's
    `enable_mic_meter` mounts `MicRecorderHost` on `default` and the
    first arm's `setAudioSource("default")` is a no-op, so the loop
    re-uses the prep's pre-built `AudioRecord` (which is silently empty
    for `MediaRecorder.AudioSource.DEFAULT` on this device).
  - Dropped the `artifact` indirection that the prior commit
    (`7ea90e9`) introduced but never wired up — the heartbeat returns
    `wav_path` and `metadata_path` directly on the capture object.
- `tests/test_pcm_mic_source_integration.py`
  - Reads the source list from `ANC_PCM_MIC_SOURCES` (space-separated),
    falling back to the full 5 sources. Passes `--reset-phone` and the
    60 s timeout by default so the test exercises the new harness.

## What still does not work
- On the LG H870 in the current dev client state, the native `AudioRecord`
  for `MediaRecorder.AudioSource.DEFAULT` is silently empty: 0 samples
  even on a freshly-launched host after 60+ s of waiting. The prior
  experiment note (`docs/experiments/2026-06-10_12-28_pcm_mic_native_module_impl.md`)
  flagged this as the device-side limit, and it is still the limit.
- The dev client as a whole is in a worse state than the prior session.
  After several force-stop + relaunch cycles, even `unprocessed` and
  `voice_communication` (which the prior note called "stable") no longer
  deliver samples in the dev client within 60 s. The first `unprocessed`
  capture in this session did upload at t≈15 s on a fresh host, but no
  subsequent run has reproduced that, and `default` has been silent
  across every probe.
- Logcat on the device is empty (`adb logcat -d` and `adb logcat -b all
  -d` both return zero lines), so the native module's `PcmMicSource`
  debug logs are not available to diagnose why `read()` is blocking on
  the `AudioRecord`.

## Verification
- `./.venv/bin/python -m pytest tests/test_pcm_mic_source_server.py
  tests/test_phone_noise_lab_server.py
  tests/test_phone_raw_audio_upload_check.py` → 15/15 pass. The harness
  changes are safe at the unit-test level.
- `ANC_RUN_PHONE_INTEGRATION=1 ./.venv/bin/python -m pytest
  tests/test_pcm_mic_source_integration.py -v -s` is skipped at the
  collection step because `ANC_RUN_PHONE_INTEGRATION` is not set, and
  would still fail if set today (the device is not delivering).

## Next-step recommendations
1. **Build a release APK** (`npx expo prebuild` + `assembleRelease`) and
   install it on the phone. The dev client / Metro / dev-launcher
   pipeline is the most likely cause of the silent `AudioRecord`. A
   release build strips that out and should match the device behaviour
   the prior note observed for `voice_communication` and
   `voice_performance`. This is option (c) from the prior note and is
   the only path that satisfies the ADR's "five distinct files" criterion
   on this device.
2. **Try a different test device.** A Pixel or Samsung on Android 12+ is
   much less likely to hit the dev-client audio HAL flakiness. A second
   device also lets the integration test assert the ADR criterion
   independently of the LG H870.
3. **Keep `--reset-between-sources` off by default** in the test. It
   adds ~50 s per source to a 5-source smoke, which is too costly for
   CI. The current default is `--reset-phone` only; the between-source
   reset is a manual flag for the operator when they want a fresh
   per-source ranking on this specific device.
4. **Promote `--sources` to a first-class env var** (already done via
   `ANC_PCM_MIC_SOURCES`) so a CI matrix can declare which sources are
   expected to work on which device, and skip the ones that don't.

## Open questions for the user
- Is the user OK with the release-build path (option 1) as the next
  blocker, or should the noise-cancelling matrix work proceed on the
  legacy `useAudioStream` (`MediaRecorder.AudioSource.MIC`) source
  using the existing `scripts/run_phone_mic_mode_explorer.py`?
- The user mentioned trying "which sound settings are best for noise
  cancelling". That question is the *secondary-path* matrix
  (`mic_config` × tone frequency × amplitude) on a single, working
  source. The PCM mic source module is required to make the source axis
  honest, but the *settings* axis (frequency, amplitude, anti-noise
  profile) can be evaluated today on the single `MIC` source the
  `useAudioStream` legacy path already provides. Should the user
  proceed with that comparison now in parallel, or wait until the PCM
  source is fully stable?
