# Experiment: live local secondary retry

## Status

`planned`. Written 2026-12-28 19:41 UTC before sound.

## Command

```bash
./.venv/bin/python scripts/prepare_phone_testbed.py --wifi-phone --mac-output-volume 40 --wait-sec 5
./.venv/bin/python scripts/run_local_secondary_baseline.py \
  http://axels-MacBook-Pro-for-Steep.local:8766 --secondary-hz 93
```

The runner uses the existing 120 Hz drift asset in a primary-only control and a matched intervention.
It calibrates a 93 Hz local tone with six-second magnitude reads, a 0.001 FS pilot, one bounded
0.002 FS retry only after a floor rejection, a 0.005 FS cap, and a repeated target check.

## Basis and safety

The iPhone is at the user's restored approximate left-ear position. This is a user-reported basis,
not an independent geometry measurement. Source volume is capped at 30 and local output at 40.
The existing 3 dB phone growth guard, 48-second auxiliary limit, watchdog, and rollback remain active.

## Planned evidence

Record quiet floor, each pilot result, selected level, repeat result, controller startup, full secondary
test interval, phone reduction during and after that test, and off-reading agreement. Stop on any failed
calibration, growth, callback, controller, or cleanup check. Release the rig and verify both players idle.
