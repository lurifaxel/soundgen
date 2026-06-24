# Experiment: LG 180 Hz gate shortlist bridge

## Status
- `in_progress`
- Start time: 2026-06-24 13:55 UTC

## Purpose
Turn the calibrated `180 Hz` gate into a reusable shortlist command that can screen a candidate family before hardware.

## Hypothesis
If the gate can emit a single promotable summary from a bundle of saved benchmark reports, then the next family screening step becomes deterministic and cheap.

## Control
The calibrated gate audit over the recent failed and known-positive promotion summaries.

## Variable
Add a shortlist command that returns exactly one promotable summary path when the gate passes it.

## Primary Metric
Whether the command selects the known positive summary and rejects the failed summaries.

## Stop Condition
Stop after one command implementation, one focused test file, and one verification run.

## Setup
- Device(s): Mac simulation only
- Signal type: saved LG `180 Hz` benchmark summaries
- Control path: `scripts/`
- Important parameters: canonical-delta gate threshold
- Hardware check: not required

## Run Command
`./.venv/bin/python -m pytest tests/test_select_lg_180hz_gate_shortlist.py`

## Results
- Pending.

## Conclusion
- Pending.
