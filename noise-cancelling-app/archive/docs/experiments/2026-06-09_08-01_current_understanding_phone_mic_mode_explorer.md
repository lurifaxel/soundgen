# Current Understanding: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 08:35 UTC`
- Scope: what the mic mode explorer has established about Android mic-source selection, app readiness, and tone scoring.

## What We Know
- The mic mode explorer can now preserve `mic_config.audio_source` through the server path.
- The explorer tone probe uses the exact requested tone frequency.
- The probe defaults to `MacBook Pro Speakers` for tone generation.
- The prep path now waits for `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic-meter readiness.
- The tone phase now waits for the requested mic source before scoring.
- A clean disable-and-reenable reset between modes made the source switching stable across runs.
- The final rerun showed all three requested modes work, but `default` still had the least-bad tone delta in this room.

## What Seems Non-Viable
- Scoring a mic source before the requested source is confirmed.
- Treating a stale heartbeat as proof that the app is ready.
- Assuming `unprocessed` or `mic` will be better than `default` without a room-specific tone test.
- Assuming the mode state is reliable without a reset between runs.

## What Still Looks Plausible
- `default` remains the safest current choice for tone pickup in this room.
- Tone-delta ranking is more informative than ambient RMS alone.

## Current Constraint
- The current room and phone placement do not make the non-default sources outperform `default`.

## Algorithm Overview
- The explorer prepares the phone, enables the mic meter, waits for app readiness, confirms the requested audio source, then scores ambient and tone windows.

## Domain Terms
- `audio_primed`: the phone app has prepared its audio session.
- `mic_config.audio_source`: the Android mic source requested by the explorer.
- `tone delta`: the tone magnitude difference between ambient and tone windows.

## Most Useful Next Experiments
- Re-run the tone probe after moving the phone or speaker if a different source mode is still worth checking.
- Otherwise, stop spending time on Android mic-source exploration and move on to source placement or volume tuning.

## What To Change
- Keep the readiness gates strict.
- Compare modes by tone delta after source confirmation.
- Keep the tone probe on the MacBook Pro Speakers by default.
- Prefer `default` for now if the goal is stronger tone pickup in this room.
- Keep the explicit disable-and-reenable reset between modes.

## What Not To Spend Time On
- Ambient-only rankings without a tone source.
- Scoring a mode before the app confirms the requested source.
- Chasing `unprocessed` or `mic` as a universal improvement over `default`.

## Evidence Links
- [2026-06-08_20-51_phone_mic_mode_tone_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-51_phone_mic_mode_tone_probe.md)
- [2026-06-08_20-40_phone_mic_mode_restart_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-40_phone_mic_mode_restart_fix.md)
- [2026-06-08_20-28_phone_mic_mode_fallback_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-28_phone_mic_mode_fallback_fix.md)

## Notes
- The white-screen symptom pointed to a readiness gate that was too weak.
- The real-device reruns confirmed the modes work, but they do not improve tone pickup in this room.
