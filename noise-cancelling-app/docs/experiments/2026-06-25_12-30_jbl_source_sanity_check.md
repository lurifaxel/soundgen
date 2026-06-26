# Experiment: JBL source sanity check

## Status
- `done`
- Start time: 2026-06-25:12-30-58
- End time:   2026-06-25:12-42-57

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- note and wrapper setup: 7 min 0 s
- test run: 2 min 0 s
- hardware run: 23 min 0 s

## Purpose
Check whether the JBL source speaker path is physically alive and phone-visible after the recent hardware move.

## Hypothesis
If the JBL source path is alive, then a bounded source-only tone run at `180 Hz` will rise above ambient in both phone telemetry and raw phone audio.

## Control
Use the same phone, Mac, server URL, and source geometry during one bounded run.

## Variable
The source amplitude ladder and the direct raw-audio confirmation window.

## Primary Metric
Raw phone `tone_mag_dbfs` delta between source-off and source-on at `180 Hz`.

## Stop Condition
Stop after one bounded prep, one source-visibility ladder, and one raw confirmation pair. Stop early on prep failure.

## Setup
- Device(s): MacBook Pro, LG phone path, JBL Flip 5 source speaker
- Signal type: source-only sine
- Control path: phone server over `adb reverse`
- Important parameters: `180 Hz`, bounded source ladder, raw confirmation pair
- Source settings: JBL Flip 5, physical volume unknown, generated source amplitude chosen from the ladder result
- If the run self-calibrates source visibility, record the calibration sweep amplitudes, the chosen source amplitude, and the calibration report path.
- Anti-noise settings: none for this run
- Commit hash: `e7d8d8210c529799a524fd502b1b3d49de864926`
- Hardware check: verify the phone app is connected and `JBL Flip 5` appears in the Mac device list before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_speaker_sanity_check.py --source-output-device "JBL Flip 5"`

Second and third attempts used:

`./.venv/bin/python scripts/run_phone_speaker_sanity_check.py --source-output-device "JBL Flip 5" --clear-phone-metro-cache`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The phone shows flat or exact-zero deltas because the speaker path, routing path, or capture path is dead.

## Artifacts
- `runs/phone_speaker_sanity_check/.../config.json`
- `runs/phone_speaker_sanity_check/.../report.json`
- `runs/phone_speaker_sanity_check/.../source_visibility/.../report.json`
- `runs/.../phone_raw_audio/*.wav`

## Results
- Device checks confirmed `JBL Flip 5` was connected and visible in `src/noise_canceller.py --list-devices`.
- First run artifact: `runs/phone_speaker_sanity_check/20260625-123400_phone_speaker_sanity_check/report.json`
- First run result: source-visibility stayed at exact `0.0 dB` from `0.04` through `0.18`.
- First run result: raw phone WAVs never appeared, so the wrapper rejected the run.
- Second run result: fresh prep led to `-120 dBFS` silence, then a stale phone heartbeat.
- Final run artifact: `runs/phone_speaker_sanity_check/20260625-124038_phone_speaker_sanity_check/report.json`
- Final run result: `0.04` to `0.10` stayed exactly `0.0 dB` over ambient.
- Final run result: `0.12` and `0.18` reached only `+3.09 dB`, and the dominant band was `50 Hz`, not `180 Hz`.
- Final run result: no candidate crossed the `+6 dB` gate, and no valid raw confirmation occurred because the phone heartbeat went stale after visibility.

## Decision
- `tune`

## Conclusion
The JBL source path is not yet a reliable `180 Hz` source for the current geometry. The evidence points to a physical, routing, or phone-state problem before any algorithm problem.

## Next Step
Do not spend more tokens on the `180 Hz` controller yet. First recover a source condition that gives at least `+6 dB` at the target band with fresh phone telemetry and a working raw WAV capture.

## Notes
The hardware was moved shortly before this run, so stale assumptions about geometry are unsafe.
The new wrapper exposed two failure classes:
- stale or frozen phone heartbeat can invalidate sanity checks
- even with fresher prep, the phone mostly does not hear meaningful `180 Hz` authority from the JBL
- The phone app itself may also have hung or stayed on the Expo launcher during part of the day, which could explain some failed probes before the deterministic prep path was fixed.
- A stuck phone app is now a reasonable suspicion for the dead-sounding runs, because later prep changes made the phone app start correctly and the speaker became audible again.
