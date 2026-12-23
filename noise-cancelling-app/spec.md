# Noise Cancelling App

The goal is at the top of [README.md](README.md#goal).

## Current setup

| Role | Device |
| --- | --- |
| Noise source (stands in for real noise) | External speaker, JBL Flip 6 |
| Microphone | Android phone, Pixel 10 |
| Anti-noise | MacBook speakers |
| Controller | Python on the MacBook |

The phone app can also act as the noise source, which was the first setup.

## Code

- `mobile/phone-noise-source/`: React Native phone app (microphone telemetry, raw capture, tone source)
- `src/`, `scripts/`, `tests/`: Python control, measurement and cancellation on the MacBook
- `protocol/`: shared JSON command and artifact schemas

## Milestones

1. Done: measure a tone and save config, command log, WAV, report and chart.
2. Done: cancel steady tones at the phone microphone on hardware.
3. Next: show the reduction where a listener's ears are, not only at one microphone position.
   Simulated so far; see [cancel at both ears](docs/paths/both-ears.md).
4. Later: the React Native app becomes the phone-side product.

Results so far are in the [README](README.md#status).
