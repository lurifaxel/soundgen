# Current Goal: Phone Mic Mode Explorer

## Snapshot
- Status: `completed`
- Last updated: `2026-06-09 08:35 UTC`
- Scope: get `scripts/run_phone_mic_mode_explorer.py` to run reliably on a real device and prove which Android mic sources are actually usable before tone scoring.

## Current Goal
Verified the mic mode explorer on the real phone with app-ready, requested-source confirmation, and per-mode reset in place. The final run showed all three modes were usable, but `default` was the best choice for tone pickup in this room.

## Previous Goal
GUI phone source probe and Mac source calibration.

## Previous Goal Status
`completed`

## Notes
- The explorer now waits for the app to report `screen=phone-noise-source`, `connection_state=connected`, and `audio_primed=true`.
- The tone probe also waits for the requested mic source to become active before scoring.
- The final rerun confirmed that the non-default modes are usable, but they did not outperform `default` for tone pickup in this room.
