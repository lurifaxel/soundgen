# Experiment: live local secondary baseline

## Status

`blocked`. Planned 2026-12-28 19:34 UTC. Calibration stopped at 19:34 UTC before the A/B comparison.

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

## Result

The phone stream and Mac output preflight passed. The 0.001 FS auxiliary probe measured
`4.5832e-05 FS` at the Mac microphone, but the quiet-floor ratio gate rejected that path.
No Steep source, primary control, or secondary tone was run. The runner restored system volume 40,
and the remote player reports `sounding=false` at volume 0.

Artifact: `runs/local-secondary-hardware/20261228-193439/summary.json`.

This run provides no secondary-test interval or post-test window. The measured path must be reviewed
before another attempt; no amplitude was inferred from the failed gate.

## Stop conditions

Stop on failed preflight, unclear auxiliary calibration, callback failure, phone growth over 3 dB, a
controller failure, or any cleanup failure. No prior calibration is reused for validation.
