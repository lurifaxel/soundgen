# Experiment: 180 Hz tracker relock decay

## Status
- `done`
- Start time: 2026-06-07:13-15-00
- End time:   2026-06-07:13-16-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: 1 min 0 s

## Purpose
Reduce overshoot when the tracker relocks to the best seen candidate after the tone worsens.

## Hypothesis
If relock amplitude decays slightly, then the tracker should overshoot less and stay closer to the best candidate on replay and live use.

## Control
The current best-candidate relock tracker stays fixed.

## Variable
The relock path now backs off amplitude by a small decay factor.

## Primary Metric
Whether relock amplitude is lower than the current candidate amplitude.

## Stop Condition
Stop after one focused unit-test pass.

## Setup
- Device(s): none, software-only
- Signal type: saved 180 Hz tracker telemetry
- Control path: `scripts/run_phone_quiet_spot_search.py`
- Important parameters: relock amplitude decay on tone worsening
- Source settings: saved `JBL Flip 6` geometry
- Anti-noise settings: saved MacBook anti path
- Commit hash: current working tree before commit
- Hardware check: not required

## Setup Command
None.

## Run Command
`./.venv/bin/python -m pytest tests/test_phone_quiet_spot_search.py`

## Procedure
1. Add a relock amplitude decay to the tracker.
2. Verify the relock candidate is damped.
3. Confirm the tracker still remembers the best candidate.

## Expected Failure Mode
The tracker still relocks at full amplitude or fails the new test.

## Artifacts
- `scripts/run_phone_quiet_spot_search.py`
- `tests/test_phone_quiet_spot_search.py`

## Results
- Focused tracker and replay tests passed.
- The relock candidate now decays below the current candidate amplitude.
- The tracker still remembers the best candidate.
- Replay and predictive regressions stayed green.

## Decision
- `promote`

## Conclusion
Relock now backs off amplitude instead of snapping back at full strength.

## Next Step
Use the decayed relock path in future live attempts, once JBL visibility returns.

## Notes
This is a small overshoot-control tweak.
