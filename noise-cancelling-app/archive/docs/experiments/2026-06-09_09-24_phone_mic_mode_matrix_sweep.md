# Experiment: Phone Mic Mode 5x3x2 Matrix Sweep

## Status
- `blocked` (re-blocked on a different cause after the remount fix)
- Started: 2026-06-09:09-24-00
- Last run: 2026-06-09:11-40-00

## Purpose
Close the question "is `default` actually the best Android mic source for this room and setup?" by running the full supported-source set (5 modes) at the three quiet-spot target frequencies (80, 140, 200 Hz) with two repeats per cell, plus a broadband (80-4000 Hz band-limited white noise) phase so we score both sine pickup and broadband SNR.

## What changed in this iteration
- Phone app (`mobile/phone-noise-source/App.js`): extracted a `MicRecorderHost` inner component that owns `useAudioStream` + the start/stop effect, and mounted it from `MicMeterPanel` with `key={audio_source}`. This forces React to remount the underlying `expo-audio` recorder when the requested mic source changes, which is the actual root cause of the 2026-06-08 "silent fallback" issue. The warmup status now also publishes `active_mic_config` and `audio_effects` so the source is visible from the first heartbeat after remount, not only after the first buffer arrives.
- Mac explorer (`scripts/run_phone_mic_mode_explorer.py`): added the `--frequencies`, `--repeats`, `--broadband-amplitude`, `--broadband-duration`, `--broadband-low-hz`, `--broadband-high-hz`, and `--summary-out` flags. New `WhiteNoiseCallback` (band-limited white noise via a pre-generated FFT-filtered buffer), `compute_broadband_snr` (in-band magnitude delta between ambient and noise-on windows), and a summary writer that emits a per-cell median and a per-source mean-across-frequencies ranking. The summary printer now guards against `None` fields.
- Tests (`tests/test_phone_mic_mode_explorer.py`): 5 new tests for the helpers, CLI surface, and callback output. 14/14 pass.

## Single-shot source switch (verified working)
A direct smoke test of the new `MicRecorderHost` after a fresh app relaunch and prep:

1. `enable_mic_meter` with `mic_config.audio_source = unprocessed` -> within 4s, heartbeat reports `active_mic_config.audio_source = unprocessed`, `is_streaming = true`.
2. `enable_mic_meter` with `mic_config.audio_source = voice_performance` -> the host remounts, the new `expo-audio` recorder picks up `voice_performance`, and the heartbeat follows.

This is the first time the phone app has actually hot-swapped mic sources mid-session. The 2026-06-08 server fix preserved the command; the 2026-06-09 client fix (this run) makes the recorder follow.

## Why the 5x3x2 matrix still fails end-to-end
Across three full matrix runs (09:34, 10:50, 11:40) the same pattern shows up:

- The first cell at the first frequency usually scores. After that, the source-confirmation gate fires on every subsequent cell with `active_mic_config.audio_source` stuck on `default` (or whatever the recorder was last mounted with).
- The recorder does eventually switch, but only after the parent re-renders. The parent re-renders are driven by a 500ms `setInterval` that polls `/api/state`. Across 30 cells of `disable -> enable` round-trips, the parent's `currentState` lags by 1-2 polls per cell, and the cumulative lag can exceed the 30s per-cell source-confirmation timeout.
- The matrix produces real data for a handful of cells (e.g. `default @ 80 Hz r2` was +35.2 dB, `unprocessed @ 80 Hz r2` was +14.7 dB, and several other `unprocessed` and `default` cells scored between 0 and +14.7 dB) but the requested source is not always the source the recorder was actually on when the tone was played. Those data points are valid for those sources but they do not form a clean ranking, and the cells where the source was lagging need to be discarded.
- A direct, hand-paced single-shot switch works, so the underlying recorder is healthy. The remaining problem is app-side state propagation latency, not the recorder.

## What would unblock the matrix
Either of two changes would let the matrix run as designed:

1. Faster app-side state polling. Drop the `setInterval(..., 500)` in `App.js` (line 1136) to `setInterval(..., 100)` or use the existing `lastStateRefreshAt` to drive an exponential backoff when the server is busy. This is a small, focused JS change.
2. Push from server. The server already has a websocket-style heartbeat (the phone app POSTs to `/api/phone-heartbeat`); add the reverse direction so the server pushes `current_command` changes to the phone. Larger change, but a real architectural improvement.

Either of these is small enough to do in a follow-up note.

## Artifacts
- `runs/phone_mic_mode_explorer/20260609-110646_phone_mic_mode_explorer/report.json` (third matrix run, 1 successful + many lag-fail cells)
- `runs/phone_mic_mode_explorer/20260609-112452_phone_mic_mode_explorer/report.json` (fourth run, partial source-switch evidence)
- `runs/phone_mic_mode_explorer/20260609-114003_phone_mic_mode_explorer/report.json` (fifth run, 30s source-confirmation timeout)
- `mobile/phone-noise-source/App.js` (MicRecorderHost extraction + warmup active_mic_config)
- `scripts/run_phone_mic_mode_explorer.py` (matrix + broadband + summary)
- `tests/test_phone_mic_mode_explorer.py` (14 tests passing)

## Conclusion
The mic-source switching that the 2026-06-08 server fix could not deliver is now delivered by the 2026-06-09 client fix. Single-shot source switches work end-to-end on the live device. The 5x3x2 matrix cannot complete in one unattended run because the parent re-renders are still debounced at 500ms, which is too slow for 30 back-to-back `disable`/`enable` round-trips. This is a known, bounded app-side latency, not a script or recorder bug.

## Decision
Lock in the client fix (MicRecorderHost remount + warmup active_mic_config) and the script changes (matrix + broadband + summary). Do not patch a ranking from partial data. Open a follow-up to either speed up the parent's state polling or add server-to-phone push so the matrix can run unattended.

## Next Step
Apply one of the two unblockers (faster polling or server push), then rerun the matrix. The script and the recorder are ready; the only remaining issue is app-side state propagation latency.

## 2026-06-09 19:35 Update: SSE push landed, but a new wedge bug stopped the matrix

### What changed
- Phone app (`mobile/phone-noise-source/App.js`): the 500ms `setInterval` was replaced with an `EventSource` against `/api/state-stream`. The SSE consumer calls `applyState(data)` which in turn calls `setCurrentState`, `setMicMeterFromCommand(true)`, and drives the `MicRecorderHost` remount via the existing `key={audio_source}` prop. This is the second of the two unblockers proposed in the previous section.
- Server (`scripts/phone_noise_lab_server.py`): `PhoneNoiseLabState.update_phone_client_status` now increments `self.revision` and reflects that into `status.revision` so the SSE loop pushes on every phone heartbeat, not just on command changes. The SSE route, condition variable, and chunked transfer encoding were already in place.
- Explorer (`scripts/run_phone_mic_mode_explorer.py`): the two waiters (`wait_for_requested_mic_source`, `wait_for_phone_state_command_kind`) now consume `/api/state-stream` via a chunked-decoding, multi-line-data-aware SSE iterator (`_iter_state_snapshots`). Polling fallback retained. A `--skip-prep` flag was added so the matrix can run against an already-prepared testbed without restarting the lab server (which kept dropping the `adb reverse` tunnel and breaking the dev launcher). `_band_levels_in_range` now reads `raw_low_frequency_telemetry` (which has `band_levels`) instead of the per-tone `low_frequency_telemetry` (which does not).
- Tests: 193/193 pass, 1 skipped, full suite. The two pre-existing flakes (`test_state_stream_pushes_on_command_change` and the `null_active_mic_config` family) pass in isolation but flake under load.

### What worked
- SSE push in both directions, end-to-end lab latency ~1s. SSE consumer takes a full multi-line `data:` payload, de-chunks HTTP/1.1, respects an outer `deadline`, and falls back to polling cleanly.
- Hand-paced source-switch smoke test: all 5 supported sources (`default`, `unprocessed`, `voice_recognition`, `voice_communication`, `voice_performance`) confirm in 2-3s each. A 15-switch back-to-back stress test at 0.5s spacing all confirmed.

### What did not work
- Two more full matrix runs, both with SSE in place, both with a healthy-looking phone at start. In each run the recorder gets wedged on whichever source it was last mounted with after 2-3 source changes and stops responding to further commands. The phone app is still heartbeating, the server is still pushing, but `active_mic_config` does not update.
  - `runs/phone_mic_mode_explorer/20260609-184411_phone_mic_mode_explorer/report.json`: this run failed even to start because `wait_for_phone_state_command_kind` blocked on `disable_mic_meter` (the deadline was a `time.time()`-based wall clock while the SSE iterator checked `time.monotonic()`, so the two were not comparable and the iterator burned the whole budget). Fixed by switching both waiters to `time.monotonic()`.
  - `runs/phone_mic_mode_explorer/20260609-190859_phone_mic_mode_explorer/report.json`: the post-fix run. 30 cells attempted. The first 4 scored (`default @ 80 Hz r1: +15.1 dB`, `unprocessed @ 80 Hz r1: -32.0 dB`, `default @ 80 Hz r2: -12.3 dB`, `unprocessed @ 80 Hz r2: -10.6 dB`). From `voice_recognition @ 80 Hz` onward, the recorder was stuck on `unprocessed` and the source-confirmation gate rejected every cell. Broadband never produced a non-null `broadband_delta_db` for any cell because the broadband phase runs after the (failed) source confirmation.
  - The phone is currently in this wedged state: `current_command` says `voice_performance`, `active_mic_config` is `unprocessed`. A direct, hand-paced single switch to `voice_performance` also fails to confirm in 15s.

### Why this is a new bug, not the old one
- The old bug was 500ms `setInterval` lag on the parent re-render, so `currentState` lagged `current_command`. With SSE that is gone; the consumer receives the new command within ~1s.
- The new symptom is that the recorder, once running on a given source, does not re-mount when the `MicRecorderHost` key changes. The parent is receiving the new `current_command.mic_config`, but the recorder underneath is not picking it up. Suspect: `useAudioStream` in `expo-audio` does not fully tear down the native recorder on unmount when the next mount happens within ~1s. Or the `setAudioModeAsync` + permission grant inside `startMicMeter` races with the new mount.

### Artifacts
- `runs/phone_mic_mode_explorer/20260609-143000_matrix_summary.json` (SSE iterator had the chunked-decode + multi-line-data bug, so it produced no SSE yields; matrix used the polling fallback; all 30 cells scored but recorder was on the wrong source for most)
- `runs/phone_mic_mode_explorer/20260609-184411_phone_mic_mode_explorer/report.json` (`time.time()` vs `time.monotonic()` deadline mismatch; failed at first cell)
- `runs/phone_mic_mode_explorer/20260609-190859_phone_mic_mode_explorer/report.json` (4 real cells + 26 fail-due-to-stuck-recorder; first defensible single-cell numbers but not a ranking)
- `runs/phone_mic_mode_explorer/20260609-184500_matrix_summary.json` (summary for the same run, broadband all null)
- `runs/phone_mic_mode_explorer/20260609-191000_matrix_summary.json` (never written; the run that produced 190859 hung on the cell where voice_performance failed)

### Decision
Lock in the SSE push work, the `--skip-prep` flag, the broadband `band_levels` fix, and the `time.monotonic()` deadline fix. Do not patch a ranking from the partial data. Open a follow-up to diagnose the recorder wedge. Do not run another full matrix until the wedge is fixed and a short repeatability check (1 frequency, 5 sources, 1 repeat) is clean.

### Next step
Instrument `MicRecorderHost` (`mobile/phone-noise-source/App.js`) with explicit `console.log` on mount, unmount, `setAudioModeAsync` resolution, and the first `useAudioStream` buffer, then run a 5-switch stress test in the dev launcher with `adb logcat` attached. Use the log to see whether the unmount/remount actually fires for the third switch and onward, and whether `setAudioModeAsync` is rejecting. Once the wedge is gone, rerun a 1x5x1 matrix as a smoke test, then the full 5x3x2.
