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
