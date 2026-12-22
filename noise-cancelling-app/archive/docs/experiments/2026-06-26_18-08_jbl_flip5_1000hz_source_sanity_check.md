# Experiment: JBL Flip 5 1000 Hz source sanity check

## Status
- `planned`
- Start time: 2026-06-26_18-08-00
- End time:   YYYY-MM-DD_HH-MM-SS

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- setup and note prep: 5 min
- run: 10 min

## Purpose
Check whether the JBL Flip 5 source path is physically alive and phone-visible using a clearly audible 1000 Hz diagnostic tone.

## Hypothesis
If the source path is healthy, then a bounded source-speaker sanity check at 1000 Hz will show positive source-over-ambient tone rise and a non-stale raw capture, because the phone mic should clearly see the tone even when 140 Hz is unreliable.

## Control
Use the same phone, Mac, server URL, and JBL Flip 5 route for the whole run.

## Variable
The source tone frequency, source amplitude ladder, and raw confirmation window.

## Primary Metric
Raw phone `tone_mag_dbfs` delta between source-off and source-on at `1000 Hz`.

## Stop Condition
Stop after one bounded prep, one source-visibility ladder, and one raw confirmation pair. Stop early on prep failure or stale telemetry.

## Setup
- Device(s): MacBook Pro, LG phone path, JBL Flip 5 source speaker
- Signal type: source-only sine
- Control path: `scripts/run_phone_speaker_sanity_check.py`
- Important parameters: `1000 Hz`, bounded source ladder, raw confirmation pair
- Source settings: JBL Flip 5, physical volume unknown, generated source amplitude chosen from the ladder result
- Anti-noise settings: none for this run
- Commit hash: unknown at note creation time
- Hardware check: verify the phone app is connected and `JBL Flip 5` appears in the Mac device list before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_speaker_sanity_check.py --source-output-device "JBL Flip 5" --source-frequency-hz 1000 --source-amplitudes 0.04,0.06,0.08,0.10,0.12,0.18`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The phone shows flat, negative, or exact-zero deltas because the speaker path, routing path, or capture path is dead or misrouted.

## Artifacts
- `runs/phone_speaker_sanity_check/.../config.json`
- `runs/phone_speaker_sanity_check/.../report.json`
- `runs/phone_speaker_sanity_check/.../source_visibility/.../report.json`
- `runs/.../phone_raw_audio/*.wav`

## Results
Pending.

## Decision
Pending.

## Conclusion
Pending.

## Next Step
Run the bounded sanity check and inspect the source-visibility and raw-audio deltas.

## Notes
This run is a diagnostic for source-path health, not an ANC tuning pass.
