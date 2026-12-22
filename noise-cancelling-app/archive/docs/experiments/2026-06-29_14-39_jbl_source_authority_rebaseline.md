# Experiment: JBL source authority rebaseline

## Status
- `running`
- Start time: 2026-06-29:14-39-54
- End time:   YYYY-MM-DD:HH-MM-SS

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- note prep: 5 min

## Purpose
Check whether the current MacBook Pro / JBL Flip 5 / LG phone setup can produce a reproducible phone-visible source-authority condition.

## Hypothesis
If the source path is still software-recoverable, then a bounded source sweep will find at least one candidate with fresh telemetry, raw capture, and source tone above ambient.

## Control
Keep the same phone, Mac, server URL, and JBL Flip 5 route during the run.

## Variable
Source frequency, source amplitude, Mac output volume, and retry behavior around stale telemetry or late raw artifacts.

## Primary Metric
Phone source tone delta over ambient at the requested frequency, plus raw capture success and telemetry freshness.

## Stop Condition
Stop after one deterministic prep, one bounded source sweep, and one raw-capture verification pass. Stop early on prep failure or stale telemetry that does not recover.

## Setup
- Device(s): MacBook Pro, JBL Flip 5, LG phone
- Signal type: source-only sine
- Control path: `scripts/run_phone_source_authority.py`
- Important parameters: `140 Hz`, fresh telemetry, raw WAV capture, bounded retries
- Source settings: JBL Flip 5, exact physical volume not yet trusted, generated source amplitude from the runner
- Anti-noise settings: none for this run
- Commit hash: `f5f75f8`
- Hardware check: verify the phone app is foregrounded, `adb reverse` is active, and `JBL Flip 5` is visible before the run

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_authority.py --source-output-device "JBL Flip 5" --anti-output-device "MacBook Pro Speakers"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The phone stays stale, raw capture fails to land, or the source tone remains at or below ambient.

## Artifacts
- `runs/phone_source_authority/.../config.json`
- `runs/phone_source_authority/.../phone_mic_samples.jsonl`
- `runs/phone_source_authority/.../report.json`
- `runs/phone_source_authority/.../latest_report.json`

## Results
Pending.

## Decision
Pending.

## Conclusion
Pending.

## Next Step
Run the deterministic prep and then the bounded source-authority sweep.

## Notes
Use result skepticism on exact `0.0` values, repeated plateaus, and stale-looking telemetry.
