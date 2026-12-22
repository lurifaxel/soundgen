# Experiment: phase-freeze hold 140 Hz

## Status
- `failed`
- Start time: 2026-05-29:08-21-00
- End time:   2026-05-29:08-31-57

## Purpose
Test whether freezing phase during the final hold helps a calibration-seeded SPSA result stay locked for the full `10 s` window.

## Hypothesis
If the final hold keeps the best `140 Hz` candidate phase fixed and only allows amplitude relock, then the final `10 s` tone reduction will improve, because the controller will stop re-anchoring phase against noisy segment-by-segment source measurements.

## Control
The latest best-so-far hold run that still re-anchored phase on every hold segment.

## Variable
Freeze phase during the hold and relock path while keeping calibration-seeded SPSA, tone-first scoring, and the best-so-far hold guard.

## Primary Metric
Phone-measured `140 Hz` tone reduction in dB versus local source-only control during the full `10 s` hold.

## Stop Condition
Stop if phase freezing still does not produce a durable improvement in the final `10 s` reduction.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, LG_H870 Android phone as mic/feedback point
- Signal type: single `140 Hz` tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, tone-first scoring, best-so-far hold guard, phase freeze during hold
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
  --final-hold-relock-rounds 3 \
  --final-hold-lock-amplitude-step 0.004 \
  --final-hold-lock-phase-step-deg 4 \
  --final-hold-freeze-phase \
  --final-hold-relock-score-sec 1.0 \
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
Phase freeze may still not be enough to keep the quiet spot stable for the full `10 s`.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- The first source-vs-anti diagnostic was misleading until the JBL Flip 5 was explicitly selected as the active Mac output. Once selected, the hardware diagnostic passed and showed real `140 Hz` authority at the phone mic.
- The phase-freeze hold path did surface some better local relock probes, including a segment with about `4.19 dB` RMS reduction and `2.17 dB` tone reduction.
- The final combined `10 s` hold still ended at `0.0 dB` tone reduction and `0.0 dB` RMS reduction.
- Final success gate: `6 dB for 10 s`, failed.

## Decision
- `repeat`

## Conclusion
Phase freeze is a useful hold helper, but it still does not solve the long-hold stability problem in this geometry. The controller can find better local points, yet the full `10 s` aggregate still collapses back to control.

## Next Step
Try a different long-hold stabilization strategy or a geometry/placement change rather than more phase-freeze tuning.

## Notes
This is a stabilization test, not a new search strategy.
