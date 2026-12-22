# Experiment: One-Command Autonomous Source Recovery

## Status
- `done`
- Start time: 2026-06-25:13-49-00
- End time:   2026-06-25:14-24-51

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- note and command setup: 0 min 0 s
- implementation and tests: 0 min 0 s
- hardware run: 0 min 0 s

## Purpose
Find whether the current untouched MacBook/JBL Flip 5/LG phone setup can produce any reliable phone-visible source condition without human intervention.

## Hypothesis
If the loop sweeps frequency, amplitude, and Mac output volume autonomously, then one source-only condition will clear the visibility gate and produce a trustworthy raw capture.

## Control
Keep the current phone, JBL source, and overall geometry fixed during each bounded pass.

## Variable
Frequency, generated source amplitude, Mac output volume, telemetry reset behavior, and raw-capture retry behavior.

## Primary Metric
Phone-visible source tone at least `+6 dB` over ambient with fresh telemetry and a real raw WAV capture.

## Stop Condition
Stop when one passing source-only condition is found or the loop produces a clear failure report with reject reasons.

## Setup
- Device(s): MacBook Pro, JBL Flip 5, LG phone
- Signal type: source-only tone sweep
- Control path: one autonomous command
- Important parameters: frequency sweep, amplitude sweep, Mac output volume sweep, bounded retries
- Source settings: JBL Flip 5, source amplitudes and volumes swept autonomously
- Anti-noise settings: none
- Commit hash: current branch state before the recovery loop
- Hardware check: confirm the phone app is foregrounded and the JBL is visible to macOS before the command starts

## Setup Command
`./.venv/bin/python scripts/prepare_phone_testbed.py`

## Run Command
`./.venv/bin/python scripts/run_phone_source_recovery.py --source-output-device "JBL Flip 5"`

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
Every software-only source candidate stays flat, stale, or misrouted, so no trustworthy source-recovery condition exists.

## Artifacts
- `runs/phone_source_recovery/.../config.json`
- `runs/phone_source_recovery/.../report.json`
- `runs/phone_source_recovery/.../source_visibility/.../report.json`
- `runs/phone_source_recovery/.../prep/.../setup_report.json`

## Results
- The autonomous wrapper now runs the full prep, visibility, raw capture, and retry loop without manual orchestration.
- The first hardware run failed on a stale phone heartbeat after visibility and showed repeated weak source estimates.
- The second hardware run completed and wrote `runs/phone_source_recovery/20260625-141844_phone_source_recovery/report.json`.
- The final report was `fail`.
- The best candidate was `140 Hz`, `0.04` source amplitude, `70` mac output volume.
- No tested candidate produced fresh telemetry plus reliable source-over-ambient recovery.
- Exact `0.0` deltas and repeated rounded values still showed up, which matches the result-skeptic warning pattern.
- A follow-up rerun after the freshness-wait fix got farther before being interrupted.
- That rerun no longer died on stale post-visibility heartbeat checks.
- The first `140 Hz` pass still stayed flat or near-flat at the phone.
- The `180 Hz` pass at `70` volume did not recover a usable source tone either.
- The rerun was aborted by the user before completion, so there is no new final report yet.

## Decision
- `done`

## Conclusion
The loop is now autonomous and bounded, but the current MacBook/JBL Flip 5/LG geometry still is not software-recoverable for source-only recovery.

## Next Step
Use the failure report and the interrupted rerun to decide whether to keep searching in software, switch source hardware, or change geometry.

## Notes
The loop must stay hands-off once launched. No manual orchestration of prep, polling, or per-candidate retries.
The interrupted follow-up rerun suggests freshness handling is better, but the phone still does not show a robust source tone in this geometry.
