# Experiment: LG default replay durability matrix planned

## Status
- `planned`
- Start time: 2026-06-23 08:59 UTC
- End time:   TBD

## Purpose
Find a durable replay-backed controller candidate for the LG default hold path.

## Hypothesis
If replay scores small perturbations well, the controller that protects p10 and mean improvement will also hold up in hardware.

## Control
- Current selected LG default replay gate.
- Baseline settings: `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.5625`, `relock_rounds=1`.

## Variable
- Raw-window, threshold, gain, and synthetic telemetry perturbations.

## Primary Metric
- Replay durability score, plus p10 and mean improvement relative to the current selected cell.

## Stop Condition
- Stop after one durability matrix pass and one ranked summary.

## Setup
- Device(s): none, offline replay only
- Signal type: saved LG 180 Hz hold artifacts
- Control path: `scripts/replay_phone_140hz_controller.py`
- Important parameters: baseline against the current selected cell and synthetic telemetry perturbations
- Commit hash: `5b4a073`
- Hardware check: none for the replay phase

## Setup Command
None.

## Run Command
TBD.

## Procedure
1. Inspect the target replay artifacts.
2. Create or update this note.
3. Verify the selected baseline settings.
4. Run the smallest meaningful replay matrix.
5. Repeat only if the ranking is ambiguous.

## Expected Failure Mode
No candidate improves p10 without worsening mean or mismatch counts.

## Artifacts
- `runs/.../replay_matrix.json`
- `runs/.../replay_matrix_summary.json`

## Results
Pending.

## Decision
- `repeat`

## Conclusion
Pending.

## Next Step
Add the replay durability matrix mode and its perturbation tests.

## Notes
Keep the hardware phase bounded until replay shows a clear winner.
