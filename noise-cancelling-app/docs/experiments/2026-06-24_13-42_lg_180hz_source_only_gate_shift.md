# Experiment: LG 180 Hz source-only gate shift

## Status
- `done`
- Start time: 2026-06-24 13:42 UTC
- End time: 2026-06-24 13:42 UTC

## Purpose
Shift the LG `180 Hz` gate from canonical-delta primacy to source-only primacy with canonical as a guardrail.

## Hypothesis
If the gate requires positive source-only final-hold reduction, it will reject the recent canonical-only promotions that failed on hardware.

## Control
The previous canonical-delta gate and shortlist path.

## Variable
Change the gate to require source-only positive final-hold reduction and canonical non-regression.

## Primary Metric
Focused gate tests and shortlist selection behavior on saved summary artifacts.

## Stop Condition
Stop after one code change, one focused test pass, and one note update.

## Setup
- Device(s): Mac simulation only
- Signal type: saved LG `180 Hz` benchmark summaries
- Control path: `src/lg_180hz_gate.py`
- Important parameters: source-only final-hold reduction, canonical guardrail
- Hardware check: not required

## Run Command
`./.venv/bin/python -m pytest tests/test_audit_lg_180hz_hardware_calibrated_gate.py tests/test_select_lg_180hz_gate_shortlist.py tests/test_screen_lg_180hz_candidate_family.py -q`

## Results
- The gate now rejects negative source-only reduction first.
- The gate still keeps canonical as a guardrail.
- The focused gate tests passed.
- The real promotion backtest over the recent benchmark roots rejected all four artifacts.
- Each artifact failed on source-only reduction, canonical guardrail, and offline benchmark status.

## Conclusion
- The gate contract now matches the current source-only objective better than the earlier canonical-delta-only filter.
