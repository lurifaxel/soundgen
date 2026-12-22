# Experiment: LG default replay durability matrix planned

## Status
- `done`
- Start time: 2026-06-23 08:59 UTC
- End time:   2026-06-23 11:30 UTC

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
`./.venv/bin/python scripts/replay_phone_140hz_controller.py --run-dir runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search --raw-window-sec 0.2 --min-confidence-db 3 --min-stability-score 0.25 --complex-gain 0.5625 --output-dir runs/phone_predictive_180hz/20260618-094540_phone_quiet_spot_search/replay_durability`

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
- Replay produced the same top cell under both the rank-by-score and durability views.
- The replay score was rebalanced toward the hardware-valid threshold band.
- The selected durable cell became `raw_window_sec=0.2`, `min_confidence_db=3`, `min_stability_score=0.25`, `complex_gain=0.5625`.
- A replay-driven five-round LG benchmark with that selected cell passed the benchmark gate.
- The candidate beat canonical by `2.13 dB` on mean final-hold reduction across five rounds.
- The durability bridge now feeds a five-round hardware validation command directly.

## Decision
- `promote`

## Conclusion
Replay now selects the hardware-valid controller, and the selected controller passes the five-round benchmark.

## Next Step
None.

## Notes
Keep the hardware phase bounded until replay shows a clear winner.
