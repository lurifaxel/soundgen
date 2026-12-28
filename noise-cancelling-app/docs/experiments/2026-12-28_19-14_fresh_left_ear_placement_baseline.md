# Experiment: fresh placement baseline after iPhone recovery

## Status

`done`. Run started 2026-12-28 19:10 UTC. This note was written afterwards from saved artifacts.

## Purpose

Repeat the steady and glide comparison after the user returned the iPhone to its intended approximate
left-ear position. The exact placement is based only on the user's report; no independent geometry check was available.

## Setup and safety

- Wi-Fi phone preflight passed at `runs/phone_testbed_setup/20261228-191039_phone_testbed_setup/setup_report.json`.
- Browser microphone streamed, MacBook Pro Speakers were selected, and local output volume was 40.
- Fresh phone calibration ran at local volume 40 with source volume 30.
- The comparison used source volume 30 and local volume 40 for both cases.
- The controller used its 3 dB growth stop. No secondary tone was controlled separately.

## Results

Calibration passed with 9.6 dB quieter at the phone. The saved 120 Hz setting changed.

| Source | Early | Middle | Late |
| --- | ---: | ---: | ---: |
| steady 120 Hz | 10.49 dB | 13.27 dB | 10.78 dB |
| glide 120 to 120.2 Hz | 9.94 dB | 10.82 dB | 10.29 dB |

Both controller cases exited successfully. The phone measurement is not a direct ear measurement.

## Restoration and artifacts

The wrapper restored the original settings. The remote player reports `sounding=false` and volume 0.
Calibration artifacts are under `runs/two-mac-recalibrate/20261228-191046/`.
Comparison artifacts are under `runs/two-mac-glide/20261228-191202/`.
The phone-beside calibration report is `runs/live-ears/20261228-191049-674008/report.json`.

## Decision

This is a fixed-position phone baseline on the user's reported placement, not proof of reduction at the ear.
The steady and glide results passed the phone-side comparison. Repeat geometry-sensitive validation if placement
or calibration provenance is questioned.
