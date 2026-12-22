# Current Goal: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 19:35 UTC`
- Scope: close the question "is `default` actually the best Android mic source for this room and setup?" by running the full 5x3x2 matrix once the recorder-stuck bug is fixed.

## Current Goal
Diagnose and fix the recorder-stuck bug in `MicRecorderHost`, then re-run the 5x3x2 matrix to produce a defensible per-source ranking. The push harness and the script are ready; the remaining issue is app-side.

## Previous Goal
Lock in the SSE push work, the `--skip-prep` flag, the broadband `band_levels` fix, and the `time.monotonic()` deadline fix. Do not patch a ranking from partial data.

## Previous Goal Status
`completed`

The SSE push work is in place end-to-end. `_iter_state_snapshots` consumes the chunked, multi-line `data:` stream correctly and `wait_for_*_mic_source` and `wait_for_phone_state_command_kind` use it with a polling fallback. A 15-switch stress test confirms every switch via SSE in 2-3 seconds. The script changes (broadband `band_levels` fix, `--skip-prep`, monotonic deadlines) are all in. Tests: 193/193 pass, 1 skipped, full suite.

## Notes
- The recorder gets stuck on whatever source it was last successfully mounted with after 2-3 source changes, even though the parent React state is updating and the server is pushing.
- The phone is currently in this wedged state: `current_command` says `voice_performance`, `active_mic_config` is `unprocessed`. A direct, hand-paced single switch also fails to confirm in 15 seconds.
- The next concrete step is to instrument `MicRecorderHost` with explicit `console.log` on mount, unmount, `setAudioModeAsync` resolution, and the first `useAudioStream` buffer, then run a 5-switch stress test in the dev launcher with `adb logcat` attached.
