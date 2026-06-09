# Current Goal: Phone Mic Mode Explorer

## Snapshot
- Status: `active`
- Last updated: `2026-06-09 08:01 UTC`
- Scope: get `scripts/run_phone_mic_mode_explorer.py` to run reliably on a real device and prove which Android mic sources are actually usable before tone scoring.

## Current Goal
Verify the mic mode explorer on the real phone, with app-ready and requested-source confirmation in place, then use the results to decide whether any mic source improves ambient pickup for ANC work.

## Previous Goal
GUI phone source probe and Mac source calibration.

## Previous Goal Status
`completed`

## Notes
- The explorer now waits for the app to report `screen=phone-noise-source`, `connection_state=connected`, and `audio_primed=true`.
- The tone probe also waits for the requested mic source to become active before scoring.
- The next rerun will decide whether the non-default Android mic modes are usable or whether `default` is still the only stable mode.
