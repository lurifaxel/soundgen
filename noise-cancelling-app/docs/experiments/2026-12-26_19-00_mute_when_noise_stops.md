# Experiment: ear mode when the noise stops, simulated

## Status
- `done`, simulated only. 2026-12-26.

## Purpose
On the Macs the noise stopped in the middle of a check and the anti-tone played on into a quiet room
(left ear -15.7 dB).

## Change
In live mode, a noise under 0.3 of its starting level at the MacBook microphone for two readings silences the
anti-tone, which is said, and said again when the noise is back. A check during which it stopped gives no figure.
At the phone, a tone 3 dB louder than before cancelling (was 6) is silenced and learned again.

## Method and result
`test_it_falls_silent_when_the_noise_stops_says_so_and_comes_back` in the made-up room: the noise drops to 0.15
for 10 s. The speakers were silent for the last 5 of them, and the check afterwards still gained over 10 dB.

## Decision
`tune`

## Next Step
On the Macs, stop the noise while at the ears.
