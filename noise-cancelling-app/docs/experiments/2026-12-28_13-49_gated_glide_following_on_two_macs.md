# Experiment: gated glide following across a second speaker test

## Status

Completed from 13:54 to 13:58 UTC on 2026-12-28 after simulation and Wi-Fi preflight passed.
The controller change is `e91ee1d`. The hardware booking is `d0531b5`.

## Purpose

Check whether refreshing the phase of an established tone during a second speaker test preserves late cancellation.

## Control

Use the volume-40 comparison from 13:32. Keep player volume 30 and the iPhone position near the usual left ear.
Take a fresh calibration at output volume 40 before the comparison.

## Metric

Compare four-second phone windows beginning near 12, 27 and 42 seconds.
Require the two off readings to agree within 1 dB. Record startup time and any second speaker test.

## Stop condition

Keep the existing controller guard and the harness abort at 3 dB of measured growth.
The wrapper stops playback and restores the original saved setting. Restore the Mac's initial volume after the run.

## Commands

From `noise-cancelling-app/`:

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py --wifi-phone --mac-output-volume 40 --wait-sec 5
./.venv/bin/python runs/two_mac_recalibrate.py http://axels-MacBook-Pro-for-Steep.local:8766
```

The comparison saves the source acknowledgment, controller launch time and phone stream sample positions.

## Artifacts

- Setup report: `runs/phone_testbed_setup/20261228-135412_phone_testbed_setup/setup_report.json`.
- Calibration and settings: `runs/two-mac-recalibrate/20261228-135414/`.
- Phone-beside report: `runs/live-ears/20261228-135418-153912/report.json`.
- Phone windows and controller logs: `runs/two-mac-glide/20261228-135536/`.
- Steady controller: `runs/always-on/20261228-135558-669301/report.json`.
- Glide controller: `runs/always-on/20261228-135708-588547/report.json`.

## Results

The phone-beside check measured 7.7 and 8.0 dB reduction and passed.
The fit warning was 100% unexplained, so the off/on measurements determined whether to proceed.

| Source | Playback begins | 12 to 16 s | 27 to 31 s | 42 to 46 s | Off difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Steady | 6.4 s | 7.6 dB | 5.4 dB | -1.3 dB | 0.07 dB |
| Glide | 8.2 s | 7.2 dB | 7.8 dB | 8.5 dB | 0.26 dB |

Positive dB means reduction at the phone. The steady tone was 1.3 dB louder in the last window.
It underwent a three-round 107 Hz test between controller updates at 22.53 and 42.07 seconds.
The first resumed update marked the 120 Hz tone lost and set its command to zero. It returned on the next update.
The glide's 147 Hz test started at 49.28 seconds, after the scored windows.
Both local volume and saved settings were restored. The remote player confirmed silence.

## Decision

Investigate the steady-tone dropout. The glide result shows strong reduction before its second speaker test.
This run does not verify the proposed correction through an overlapping hardware glide test.
