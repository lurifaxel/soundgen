# Experiment: 180 Hz tracker best-candidate relock

## Status
- `done`
- Start time: 2026-06-07:13-07-00
- End time:   2026-06-07:13-10-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 3 min 0 s

## Purpose
Keep the 180 Hz tracker from drifting farther away when the measured tone gets worse.

## Hypothesis
If the tracker relocks to the best seen candidate when tone magnitude worsens, then it should reduce overshoot and false confidence on replay and live use.

## Control
The current normalized complex-step tracker stays fixed.

## Variable
The tracker now remembers the best candidate and relocks to it when the tone worsens.

## Primary Metric
Whether the tracker returns a relock candidate instead of only freezing.

## Stop Condition
Stop after one focused unit-test pass.

## Setup
- Device(s): none, software-only replay
- Signal type: saved 180 Hz tracker telemetry
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: `min_confidence_db = 0.0`, `use_complex_step = false` in the unit test
- Source settings: saved `JBL Flip 6` geometry
- Anti-noise settings: saved MacBook anti path
- Commit hash: current working tree before commit
- Hardware check: not required

## Setup Command
None.

## Run Command
`./.venv/bin/python -m pytest tests/test_phone_quiet_spot_search.py`

## Procedure
1. Add a best-candidate relock path to the live tracker.
2. Confirm the tracker summary reports the remembered best candidate.
3. Verify the new relock behavior in a focused unit test.

## Expected Failure Mode
The tracker still only freezes, or relocks to the wrong candidate.

## Artifacts
- `scripts/run_phone_quiet_spot_search.py`
- `tests/test_phone_quiet_spot_search.py`

## Results
- Focused tracker and replay tests passed.
- Replay on the saved 180 Hz hold still saw stale telemetry after the first update.
- The new relock path now exists for the live tracker.
- Replay report:
  - `raw_capture_pairs = 1`
  - `raw_capture_failure_mode = raw control and candidate captures are identical to full precision`
  - `complex_tone_updates = 1`
  - `control_law_variants = 10`
  - `tracker.last_update_reason = stale_telemetry`
  - `tracker.best_candidate = {'frequency_hz': 180.0, 'amplitude': 0.000928, 'phase_deg': 201.983}`

## Decision
- `promote`

## Conclusion
The live complex-step path needed the same relock bookkeeping as the phase path.

## Next Step
Keep using the relock path on future live runs, but do not expect this saved stale report to move much farther.

## Notes
This is a live tracker change, not a replay-only change.
