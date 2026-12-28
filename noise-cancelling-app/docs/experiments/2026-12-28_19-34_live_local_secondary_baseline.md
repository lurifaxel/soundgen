# Experiment: live local secondary baseline

## Status

`planned`. Written 2026-12-28 19:34 UTC before sound.

## Purpose

Compare a matched 120 Hz drift control with the same drift plus a measured local secondary tone.
The phone is at the user's restored approximate left-ear position. Geometry is based on that report only.

## Commands

Preflight:

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py --wifi-phone --mac-output-volume 40 --wait-sec 5
```

Bounded runner:

```bash
./.venv/bin/python scripts/run_local_secondary_baseline.py \
  http://axels-MacBook-Pro-for-Steep.local:8766 --secondary-hz 93
```

The runner performs a quiet-floor, 0.001 FS probe, and repeat calibration. It targets 0.000175 FS
at the Mac microphone and refuses a selected digital peak above 0.005 FS. It uses source volume 30,
local volume 40, the existing drift source, a 48-second auxiliary limit, and the existing 3 dB growth guard.

## Planned evidence

Record the measured auxiliary path and callback health, the full secondary test interval, and the first
42 to 46 second post-test phone window. Verify the remote player, auxiliary stream, system volume, and
saved settings are restored before releasing the rig.

## Stop conditions

Stop on failed preflight, unclear auxiliary calibration, callback failure, phone growth over 3 dB, a
controller failure, or any cleanup failure. No prior calibration is reused for validation.
