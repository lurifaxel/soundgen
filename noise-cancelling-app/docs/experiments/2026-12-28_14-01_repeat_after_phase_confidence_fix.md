# Experiment: repeat the fixed-phone comparison after the confidence fix

## Status

Started at 14:04 UTC on 2026-12-28 after simulation and Wi-Fi preflight passed.
The confidence fix is `836d29d`. The hardware booking is `afe63b1`.

## Purpose

Check whether the steady tone keeps playing after a second speaker test.
Repeat the 120 Hz glide as a control for the earlier improvement.

## Control

Reuse the measured volume-40 setting from 13:54 and keep the source at player volume 30.
The iPhone stays near the usual left-ear position. Record any second tone and its test length separately.

## Metric

Record startup and four-second phone reduction windows near 12, 27 and 42 seconds.
Require the two off readings to agree within 1 dB.
Check whether the controller marks 120 Hz lost after the secondary test.

## Stop condition

Maintain the existing growth guard and stop on more than 3 dB of measured growth.
Restore the saved settings and initial output volume after the run.

## Commands

From `noise-cancelling-app/`:

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py --wifi-phone --mac-output-volume 40 --wait-sec 5
./.venv/bin/python runs/two_mac_reuse.py http://axels-MacBook-Pro-for-Steep.local:8766 \
  runs/two-mac-recalibrate/20261228-135414/settings.after.json
```

## Results

Both controller processes exited successfully. The steady run passed startup in 6.4 seconds.
The glide started at 39.2 seconds and failed the startup target.

| Source | Early drop | Middle drop | Late drop | Off difference |
| --- | ---: | ---: | ---: | ---: |
| Steady | 8.05 dB | 8.21 dB | 8.19 dB | 0.08 dB |
| Glide | 0.51 dB | -0.43 dB | -1.85 dB | 0.08 dB |

The steady saved probe passed. Its report contains no secondary speaker test.
The glide saved probe was refused at 6.87 seconds, with doubt 0.367 and heard ratio 0.385.
The full 120 Hz test ended at 37.89 seconds after five rounds. No secondary test followed.
The glide's late window grew 1.85 dB. The existing 3 dB abort threshold was not crossed.

## Decision
`tune`. Steady cancellation held, but the glide failed the startup and reduction goals.
The run did not exercise the long secondary-test confidence fix.

## Artifacts

- Setup report: `runs/phone_testbed_setup/20261228-140434_phone_testbed_setup/setup_report.json`.
- Wrapper and settings: `runs/two-mac-reuse/20261228-140436/`.

## Next Step
Investigate saved-probe refusal during a glide before repeating hardware validation.

## Cleanup
The remote player reported silence, the Mac volume returned to 70, and saved settings matched the original copy.
