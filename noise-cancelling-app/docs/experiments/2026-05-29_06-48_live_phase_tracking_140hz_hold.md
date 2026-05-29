# Experiment: live phase-tracking 140 Hz hold

## Status
- `running`
- Start time: 2026-05-29:06-48-00
- End time:   YYYY-MM-DD:HH-MM-SS

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Check whether re-anchoring the anti-phase on every hold segment keeps the 140 Hz quiet spot stable longer than the previous fixed-bias hold.

## Hypothesis
If the final hold recomputes its phase bias from the current source-only control segment on every 1-second segment, then the phone-measured 140 Hz reduction will stay closer to the short-lived SPSA candidate and improve the full 10-second hold, because the controller tracks phase drift instead of freezing the initial bias.

## Control
The previous phase-lock strong-seed hold that started from the strongest short-lived candidate but still failed the 10-second hold.

## Variable
Update the hold phase bias every segment from the live source-only control phase instead of keeping the initial bias fixed for the entire hold.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if live phase re-anchoring still cannot keep the long hold near the short-proof level.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, live phase re-anchoring per segment
- Source settings: JBL Flip 5 source, source amplitude `0.16`
- Anti-noise settings: Mac output device `2`, anti-noise amplitude within the same search bounds
- Commit hash: current working tree before this run
- Hardware check: explicitly verify phone heartbeat, mic meter, JBL visibility, and Mac output devices before the run

## Run Command
```bash
./.venv/bin/python scripts/run_phone_quiet_spot_search.py \
  --source-output-device 3 \
  --anti-output-device 2 \
  --server-url http://127.0.0.1:8765 \
  --source-frequency-hz 140 \
  --source-amplitude 0.16 \
  --search-frequencies-hz 140 \
  --search-amplitudes 0.06 \
  --search-phases-deg 0 \
  --search-mode spsa \
  --secondary-path-ir runs/20260528-200942/secondary_path_ir.npy \
  --secondary-path-report runs/20260528-200942/secondary_path_report.json \
  --spsa-rounds 6 \
  --spsa-amplitude-step 0.01 \
  --spsa-phase-step-deg 18 \
  --spsa-move-fraction 0.4 \
  --spsa-amplitude-decay 0.8 \
  --spsa-phase-decay 0.8 \
  --spsa-seed 1 \
  --interleave-control \
  --target-reduction-db 6 \
  --required-success-sec 10 \
  --final-hold-sec 10 \
  --final-hold-segment-sec 1 \
  --final-hold-relock-rounds 0 \
  --final-control-sec 10
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the controlled audio diagnostic first.
5. Run the smallest meaningful test.
6. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The source phase drifts in a way that the per-segment re-anchoring still cannot compensate for, so the long hold remains weak.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.08 / 299.85°`
- Best single evaluation: `4.38 dB` reduction vs local source-only control
- Confirmed mean: `-3.13 dB` across the strongest repeatable candidate
- Final 10-second hold: `0.00086 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
Re-anchoring the anti-phase on every hold segment did not improve the long hold. The source-phase telemetry is useful as a diagnostic and search signal, but by itself it is not a stability fix in this geometry.

## Next Step
Treat live phase telemetry as a helper signal only; the next useful change is to combine it with a different relock or search strategy, not to rely on phase re-anchoring alone.

## Notes
This run keeps the calibration-seeded SPSA search but changes only how the final hold tracks phase across segments.
