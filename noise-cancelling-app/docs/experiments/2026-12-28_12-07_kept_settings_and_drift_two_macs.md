# Experiment: kept settings and drift across two Macs

## Status
- `done`. Written afterwards from saved reports, 2026-12-28.
- Saved reports were written between 12:08 and 12:22 UTC.

## Purpose
Check whether kept settings start reliably at 100 and 120 Hz, and whether always-on follows a drifting tone.

## Method
The other Mac played the noise. The phone was used for a beside-head measurement and the local Mac ran always-on.
The saved reports identify the local model as MacBookPro18,3 and volume as 70.
The exact shell commands, setup results and commit were not recorded in these reports.

## Artifacts
Paths below are relative to the app directory.

| Report | Written UTC | Evidence |
| --- | --- | --- |
| `runs/always-on/20261228-120706-249900/report.json` | 12:08 | 120 Hz, passed |
| `runs/always-on/20261228-120815-777685/report.json` | 12:09 | 100 Hz, passed |
| `runs/always-on/20261228-121935-754764/report.json` | 12:20 | 120 Hz drift, passed |
| `runs/always-on/20261228-122100-775196/report.json` | 12:22 | 120 Hz drift, passed |
| `runs/live-ears/20261228-121658-784136/report.json` | 12:18 | Phone beside, passed |

## Results
- All four always-on reports show no troubles. Their expected reduction is 10 dB.
- That figure is a controller estimate. It is not a measured reduction at the phone.
- The two drift reports end near 120.09 and 120.12 Hz respectively.
- The beside report measured 9.17 dB quieter at 5.12 s and 7.83 dB at 60.25 s.

### Measured at the phone (added from the runner's own readings)
The phone was an old iPhone (iOS 16.7, Safari) where the head usually is, streaming at 8 kHz; main at c121e5d.
Checked first: a 120 Hz tone stood 40 dB clear and steady within 0.2 dB over 10 s, with two glitches of about 1 s and
one lasting 2.8 dB step in 84 s. Other Mac volume 60 at 120 Hz and 27 at 100 Hz. Settings were those kept that
morning with another phone, about 3 hours earlier; no `y` was pressed.

| Steady tone | quieter than off | same morning |
| --- | --- | --- |
| 120 Hz | 19 dB (by second: 12 to 31) | 11.9 dB |
| 100 Hz | 9 dB | about 12.7 dB |
| 100 Hz, phone beside measured anew | 8.5 dB | |

Glide `sounds/glide-120-to-120.2Hz.wav`, dB quieter than off, at 10, 20, 30, 40, 50 and 60 s after starting:

| Run | against off before | against off after | off after minus before |
| --- | --- | --- | --- |
| 1 | 14.5, 11.8, 12.1, 10.7, 14.0, 15.0 | 14.2, 11.5, 11.8, 10.4, 13.7, 14.7 | -0.3 dB |
| 2 | 14.8, 10.5, 8.3, 8.0, 7.5, 18.6 | 8.5, 4.2, 2.0, 1.7, 1.2, 12.3 | -6.3 dB |
| before PR 415 (09:43) | 2.8, 0.5, 3.7, 5.9, 8.0, 11.6 | 2.3, 0.0, 3.2, 5.4, 7.5, 11.1 | -0.5 dB |

Run 1 holds at least 10 dB throughout. In run 2 the two "off" readings differ by 6 dB, so its figures cannot be
trusted. No stalls or refused quick starts.

## Limits
The reports do not establish the sound at either ear. The phone checks came from a separate run.
The drift reports alone cannot establish acoustic reduction or compare it against a steady tone.
The exact source settings and saved setting used are not recorded in these reports.

## Decision
`repeat`

## Conclusion
Always-on passed its internal checks at both steady pitches and on the two drifting runs.
The separate beside run measured a drop at the phone.

## Next Step
Compare steady and drifting tones with matched phone checks before claiming a measured drift reduction.
