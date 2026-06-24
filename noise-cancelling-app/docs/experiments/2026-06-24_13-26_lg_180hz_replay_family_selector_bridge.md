# Experiment: LG 180 Hz replay family selector bridge

## Status
- `done`
- Start time: 2026-06-24 13:26 UTC
- End time: 2026-06-24 13:26 UTC

## Purpose
Turn a saved replay report into a ranked candidate family that can be handed to the hardware gate.

## Hypothesis
If the replay report already contains a durability matrix, the selector can surface the strongest family without rebuilding the search.

## Control
The existing replay durability benchmark flow.

## Variable
Add a selector that reads replay reports and returns the best durability-scored family.

## Primary Metric
Whether the selector picks the known `180 Hz` replay family with the highest durability score.

## Stop Condition
Stop after one selector implementation, one focused test file, and one verification run.

## Setup
- Device(s): Mac simulation only
- Signal type: saved LG `180 Hz` replay reports
- Control path: `scripts/`
- Important parameters: selected durability score
- Hardware check: not required

## Run Command
`./.venv/bin/python scripts/select_lg_180hz_replay_family.py runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay_durability_v2/replay_report.json`

## Results
- The selector picked the saved replay family with durability score `17.60633557401072`.

## Conclusion
- A replay report can now be turned into a ranked family input for the hardware gate.
