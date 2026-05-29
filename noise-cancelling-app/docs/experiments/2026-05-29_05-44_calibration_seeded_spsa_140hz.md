# Experiment: calibration-seeded SPSA for 140 Hz

## Status
- `done`
- Start time: 2026-05-29:05-44-00
- End time:   2026-05-29:05-51-59

## Purpose
Test whether a calibration-seeded SPSA loop can improve the 140 Hz quiet spot faster than the current grid/refinement search.

## Hypothesis
If we start from the secondary-path calibration seed and let SPSA perturb amplitude and phase, then the phone-measured 140 Hz reduction will improve and may become more stable, because the search begins near a geometry-aware candidate instead of from a blind grid.

## Control
Current calibration-seeded quiet-spot search with grid/refinement and confirmation.

## Variable
Replace the refinement stage with SPSA-style perturb-and-update steps around the calibrated 140 Hz seed.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control, especially the best repeatable reduction and the final hold.

## Stop Condition
Stop if the controller repeatedly worsens the metric, becomes unstable, or cannot beat the current search path within a short focused run.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded start, amplitude/phase update only, current geometry
- Source settings: JBL Flip 5 source, source amplitude around the current `0.16` preset unless the experiment changes it
- Anti-noise settings: Mac output device set to the speaker path used in prior runs, anti-noise amplitude allowed to move inside the existing search bounds
- Commit hash: TBD
- Hardware check: confirm the phone heartbeat, mic meter, JBL visibility, and Mac output devices before starting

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
  --spsa-rounds 4 \
  --spsa-amplitude-step 0.02 \
  --spsa-phase-step-deg 30 \
  --spsa-move-fraction 0.5 \
  --spsa-amplitude-decay 0.75 \
  --spsa-phase-decay 0.75 \
  --spsa-seed 0 \
  --interleave-control \
  --target-reduction-db 3 \
  --required-success-sec 2 \
  --final-hold-sec 2 \
  --final-control-sec 2
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The SPSA updates fail to improve the metric, or the result only works for a single transient hold and does not become repeatable.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-054919_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-054919_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-054919_phone_quiet_spot_search/report.json`

## Results
The run completed successfully and produced a short-lived but real improvement around `140 Hz`, but it did not meet the `3 dB for 2 s` success gate.

Key results:
- Calibration seed loaded from `runs/20260528-200942/secondary_path_ir.npy`
- Seed candidate: `140 Hz / 0.09 / 281.85°`
- Best evaluated SPSA candidate: `140 Hz / 0.06125 / 261.225°`
- Best evaluated reduction: `3.82 dB` versus local source-only control
- Confirmation mean reduction: `2.44 dB` over 2 repeats
- Final hold reduction: `1.84 dB` over 2 s
- Best single confirmation repeat: `2.91 dB`

Notable pattern:
- The SPSA perturbations found a better candidate than the calibration seed.
- The strongest candidate did not hold up as a repeatable confirmation or final hold.
- Tone-bin telemetry and RMS both moved in the right direction on the best candidate, but not enough to clear the gate.

## Decision
- `tune`

## Conclusion
Calibration-seeded SPSA is a real improvement over the previous seed-only search, but under the current geometry it still does not hold a stable enough quiet spot. The algorithm can find a short-lived better point; the remaining problem is confirmation and stability.

## Next Step
Tune the SPSA gains and/or the physical geometry, then rerun the 140 Hz proof with the same calibration-seeded path.

## Notes
Keep the harness intact; change the search/update rule, not the surrounding experiment plumbing.
