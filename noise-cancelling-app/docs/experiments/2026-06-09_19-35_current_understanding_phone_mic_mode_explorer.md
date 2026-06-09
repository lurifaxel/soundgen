# Current Understanding: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 19:35 UTC`
- Scope: what the mic mode explorer has established about Android mic-source selection, app readiness, tone scoring, and the push-based harness that replaced polling.

## What We Know
- The mic mode explorer can preserve `mic_config.audio_source` through the server path.
- The explorer tone probe uses the exact requested tone frequency.
- The probe defaults to `MacBook Pro Speakers` for tone generation.
- The prep path waits for `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic-meter readiness.
- The tone phase waits for the requested mic source before scoring.
- SSE push now drives the harness in both directions. The phone app's `EventSource` against `/api/state-stream` updates `currentState` in roughly 1 second. The Mac explorer's `_iter_state_snapshots` consumes the same stream with a polling fallback.
- The server increments its revision on phone heartbeats as well as on command changes, so every phone status update produces an SSE push.
- `_band_levels_in_range` reads `raw_low_frequency_telemetry` for broadband scoring, so the broadband path is wired correctly even though no full matrix has produced a broadband number yet.
- A hand-paced 5-source switch (and a 15-switch back-to-back stress test) both confirm via SSE in 2-3 seconds per switch.

## What Seems Non-Viable
- Scoring a mic source before the requested source is confirmed.
- Treating a stale heartbeat as proof that the app is ready.
- Assuming `unprocessed` or `mic` will be better than `default` without a room-specific tone test.
- Running the full 5x3x2 matrix in one unattended pass before the recorder-stuck bug is fixed.

## What Still Looks Plausible
- `default` remains the safest current choice for tone pickup in this room.
- Tone-delta ranking is more informative than ambient RMS alone.
- Once the recorder stops wedging mid-matrix, the SSE-fed harness should be able to drive the full 5x3x2 cleanly.

## Current Constraint
- The phone's `MicRecorderHost` stops remounting onto a new audio source after two or three back-to-back switches. The phone is still heartbeating, the server is still pushing, and the parent `currentState` is updating, but the underlying `expo-audio` recorder does not pick up the new `audio_source`. The recorder stays on whatever source it was last successfully mounted with. This is a real app bug, not a transport bug. Suspected cause: `useAudioStream` does not fully tear down the native recorder on unmount when the next mount happens within ~1 second, or `setAudioModeAsync` / permission grant races with the remount.

## Algorithm Overview
- The explorer prepares the phone, enables the mic meter, waits for app readiness, confirms the requested audio source, then scores ambient and tone windows.
- The push harness is: phone heartbeats -> server `_notify_subscribers` -> SSE stream -> Mac iterator yields -> waiter returns. The polling fallback is the original `fetch_json(/api/phone-heartbeat)` loop.

## Domain Terms
- `audio_primed`: the phone app has prepared its audio session.
- `mic_config.audio_source`: the Android mic source requested by the explorer.
- `tone delta`: the tone magnitude difference between ambient and tone windows.
- `MicRecorderHost`: the inner React component that owns `useAudioStream` + the start/stop effect, keyed by `micConfig.audio_source` so a source change forces a remount.

## Most Useful Next Experiments
- Instrument `MicRecorderHost` with explicit `console.log` on mount, unmount, `setAudioModeAsync` resolution, and the first `useAudioStream` buffer, then run a 5-switch stress test with `adb logcat` attached to see whether the unmount/remount actually fires for the third switch and onward.
- Once the wedge is gone, run a 1-frequency x 5-source x 1-repeat matrix as a smoke test, then the full 5x3x2.

## What To Change
- Keep the SSE push path as the primary waiter, with polling as a fallback.
- Always use `time.monotonic()` for deadlines so they are comparable with the SSE iterator's internal clock.
- Keep the `time.monotonic()` deadline bounded to half the outer budget, so the polling fallback always has time to run.
- Keep the explicit disable-and-reenable reset between modes.
- Keep `--skip-prep` available so the matrix can run against an already-prepared testbed.
- Do not patch a ranking from partial data.

## What Not To Spend Time On
- Ambient-only rankings without a tone source.
- Scoring a mode before the app confirms the requested source.
- Another full matrix run until the recorder-stuck bug is fixed.
- Polling faster than SSE; the push path is faster and we are using it.

## Evidence Links
- [2026-06-09_09-24_phone_mic_mode_matrix_sweep.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_09-24_phone_mic_mode_matrix_sweep.md) (matrix sweep; this note's parent)
- [2026-06-09_08-01_current_goal_phone_mic_mode_explorer.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-09_08-01_current_goal_phone_mic_mode_explorer.md) (pre-SSE goal)
- [2026-06-08_20-51_phone_mic_mode_tone_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-51_phone_mic_mode_tone_probe.md)
- [2026-06-08_20-40_phone_mic_mode_restart_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-40_phone_mic_mode_restart_fix.md)
- [2026-06-08_20-28_phone_mic_mode_fallback_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-28_phone_mic_mode_fallback_fix.md)

## Notes
- The 500ms polling was the cause of the original matrix lag; replacing it with SSE on both sides moved the latency to ~1 second end-to-end and unblocked hand-paced source switches.
- The new wedge is downstream of that: the recorder stops remounting after a few switches even though the parent state is updating correctly.
- Two of the existing server tests are pre-existing flakes (pass in isolation, fail under load). The flake is a harness-level thread-scheduling issue, not an SSE bug, and is unrelated to the matrix.
