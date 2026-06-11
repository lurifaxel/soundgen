# Current Goal: Phone Mic Mode Explorer

## Snapshot
- Status: `blocked`
- Last updated: `2026-06-11 09:30 UTC`
- Scope: get the 1x5x1 PCM mic source integration smoke green on the LG
  H870 so the noise-cancelling matrix can rank the five
  `MediaRecorder.AudioSource` values honestly and the user can iterate
  on "which sound settings are best for noise cancelling".

## Current Goal
Decide with the user which of the three next-step paths to take on the
device-side blocker, then act on it. Do not run another
`scripts/run_pcm_mic_source_smoke.py` invocation expecting 5/5
captures until the device is unstuck.

## Previous Goal
Decide whether to (a) port the phone app to `useAudioRecorder` so the
source-ranking question can be answered, or (b) close the
source-exploration thread and move on to room / placement / volume
questions.

## Previous Goal Status
`completed`

The thin native `expo-pcm-mic-source` module landed (ADR 0001,
`docs/adrs/0001-android-mic-source-native-module.md`). The 1x5x1 smoke
exists at `scripts/run_pcm_mic_source_smoke.py` and the per-source
server round-trip test (`tests/test_pcm_mic_source_server.py`) passes
5/5. The on-device integration test
(`tests/test_pcm_mic_source_integration.py`) is wired but the LG H870
dev client is in a state where the native `AudioRecord` is silently
empty for all five sources after the first capture; see
`docs/experiments/2026-06-10_12-28_pcm_mic_native_module_impl.md` and
`docs/experiments/2026-06-11_09-30_pcm_mic_source_smoke_stabilize.md`.

## Notes
- The harness improvements in
  `docs/experiments/2026-06-11_09-30_pcm_mic_source_smoke_stabilize.md`
  are real and useful: `--sources`, `--reset-phone`,
  `--reset-between-sources`, and the 60 s default timeout. They are
  gated on the device being willing to deliver, which it currently
  is not in the dev client.
- The matrix numbers from 2026-06-09 are still not valid as a per-source
  ranking (all cells were the same `MediaRecorder.AudioSource.MIC`
  source). The 1x5x1 smoke needs to actually produce 5 distinct files
  before the matrix can be re-run honestly.
- The noise-cancelling *settings* question (tone frequency × amplitude
  × anti-noise profile) does not strictly need the PCM source module
  to be operational; the legacy `useAudioStream` on the single
  `MediaRecorder.AudioSource.MIC` source already supports it via
  `scripts/run_phone_mic_mode_explorer.py`. The two questions can be
  pursued in parallel.
