# Current Understanding: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 08:01 UTC`
- Scope: what the mic mode explorer has established about Android mic-source selection, app readiness, and tone scoring.

## What We Know
- The mic mode explorer can now preserve `mic_config.audio_source` through the server path.
- The explorer tone probe uses the exact requested tone frequency.
- The probe defaults to `MacBook Pro Speakers` for tone generation.
- The prep path now waits for `screen=phone-noise-source`, `connection_state=connected`, `audio_primed=true`, and mic-meter readiness.
- The tone phase now waits for the requested mic source before scoring.

## What Seems Non-Viable
- Scoring a mic source before the requested source is confirmed.
- Treating a stale heartbeat as proof that the app is ready.

## What Still Looks Plausible
- `default`, `unprocessed`, `mic`, and other Android audio sources may still differ meaningfully once the app is fully ready.
- Tone-delta ranking should be more informative than ambient RMS alone.

## Current Constraint
- The real-device rerun is still needed to confirm whether the app-ready gate and source confirmation make the non-default modes trustworthy.

## Algorithm Overview
- The explorer prepares the phone, enables the mic meter, waits for app readiness, confirms the requested audio source, then scores ambient and tone windows.

## Domain Terms
- `audio_primed`: the phone app has prepared its audio session.
- `mic_config.audio_source`: the Android mic source requested by the explorer.
- `tone delta`: the tone magnitude difference between ambient and tone windows.

## Most Useful Next Experiments
- Rerun `scripts/run_phone_mic_mode_explorer.py` with `default`, `unprocessed`, and `mic`.
- Extend the run to the other Android sources only after the first three modes are trustworthy.

## What To Change
- Keep the readiness gates strict.
- Compare modes by tone delta after source confirmation.
- Keep the tone probe on the MacBook Pro Speakers by default.

## What Not To Spend Time On
- Ambient-only rankings without a tone source.
- Scoring a mode before the app confirms the requested source.

## Evidence Links
- [2026-06-08_20-51_phone_mic_mode_tone_probe.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-51_phone_mic_mode_tone_probe.md)
- [2026-06-08_20-40_phone_mic_mode_restart_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-40_phone_mic_mode_restart_fix.md)
- [2026-06-08_20-28_phone_mic_mode_fallback_fix.md](/Users/axel/Dev/soundgen/noise-cancelling-app/docs/experiments/2026-06-08_20-28_phone_mic_mode_fallback_fix.md)

## Notes
- The white-screen symptom pointed to a readiness gate that was too weak.
- The next rerun should tell us whether the non-default mic sources really work on-device.
