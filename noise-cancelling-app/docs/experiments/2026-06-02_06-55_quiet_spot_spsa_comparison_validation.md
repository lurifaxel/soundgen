# Experiment: quiet-spot SPSA comparison validation

## Status
- `done`
- Start time: 2026-06-02:06-55-00
- End time: 2026-06-02:07-06-00

## Purpose
Validate the calibration-seeded quiet-spot SPSA family as part of the algorithm comparison series on the live JBL / Mac / Android chain.

## Hypothesis
The calibration-seeded SPSA path will still produce the strongest short-lived `140 Hz` quiet-spot result of the new algorithm families, even if it does not yet hold the full `6 dB for 10 s` gate.

## Control
The earlier calibration-seeded `140 Hz` quiet-spot proof and the current JBL / Mac / Android geometry.

## Variable
Calibration-seeded quiet-spot SPSA search settings.

## Primary Metric
Best confirmed `140 Hz` reduction and final hold behavior from `scripts/run_phone_quiet_spot_search.py`.

## Stop Condition
Stop after one short validation run that is comparable to the earlier SPSA proof and clearly records whether the family still holds the strongest short-lived cancellation.

## Setup
- Hardware path: JBL Flip 5 source, MacBook anti-noise, Android phone mic
- Tone target: `140 Hz`
- Repo entry point: `scripts/run_phone_quiet_spot_search.py`
- Secondary-path calibration: `runs/20260528-200942/secondary_path_ir.npy`
- Commit hash: current working tree before this run

## Run Command
`./.venv/bin/python scripts/run_phone_quiet_spot_search.py --source-output-device 3 --anti-output-device 2 --server-url http://127.0.0.1:8765 --source-frequency-hz 140 --source-amplitude 0.16 --source-sample-rate 44100 --anti-sample-rate 48000 --search-frequencies-hz 140 --search-amplitudes 0.03,0.06,0.09 --search-phases-deg 0,90,180,270 --search-mode spsa --secondary-path-ir runs/20260528-200942/secondary_path_ir.npy --secondary-path-report runs/20260528-200942/secondary_path_report.json --spsa-rounds 4 --spsa-amplitude-step 0.01 --spsa-phase-step-deg 18 --spsa-move-fraction 0.4 --spsa-amplitude-decay 0.8 --spsa-phase-decay 0.8 --spsa-seed 1 --settle-sec 0.8 --source-warmup-sec 5 --score-sec 1.2 --baseline-sec 2 --final-hold-sec 2 --final-control-sec 2 --confirmation-candidates 3 --confirmation-repeats 2 --confirmation-score-sec 1.0 --final-hold-relock-score-sec 1.0 --target-reduction-db 3 --required-success-sec 2 --max-instant-worsening-db 1 --max-peak-dbfs -3 --poll-sec 0.25 --output-dir runs/phone_quiet_spot_search`

## Procedure
1. Run the calibration-seeded SPSA path on the current hardware chain.
2. Record the best confirmed candidate and the final hold.
3. Compare the result against the earlier short quiet-spot proof.
4. Update the note with the actual outcome and artifact paths.

## Expected Failure Mode
The quiet-spot SPSA path no longer produces the strongest short-lived candidate, or the hold remains too unstable for the current geometry.

## Artifacts
- `runs/phone_quiet_spot_search/20260602-070104_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260602-070104_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260602-070104_phone_quiet_spot_search/report.json`

## Results
The calibration-seeded SPSA path still found a positive short-lived `140 Hz` pocket, but the final short hold did not retain a measurable advantage over control.

Key report values from `runs/phone_quiet_spot_search/20260602-070104_phone_quiet_spot_search/report.json`:
- Best score: `2.7618 dB` reduction at `140 Hz / 0.08 / 299.85°`
- Confirmed best summary: `-0.0209 dB` mean reduction over 2 repeats
- Final 2-second hold: `null` reduction in the report gate summary, with the segment data showing candidate-only hold values and no populated control samples for the final hold control branch
- Success gate: failed the `3 dB for 2 s` target

## Decision
- `repeat`

## Conclusion
Calibration-seeded SPSA still behaves like the strongest short-lived quiet-spot family, but on this validation run it did not survive the final hold cleanly enough to count as a pass.

## Next Step
Use this as the final quiet-spot comparison artifact for the algorithm series, then synthesize the overall algorithm ranking into the current understanding note if needed.

## Notes
This family is hardware-only in the current repo comparison series; it is treated separately from the simulation-capable adaptive-filter family.
