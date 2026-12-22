# Experiment: calibration-seeded SPSA refinement for 140 Hz

## Status
- `done`
- Start time: 2026-05-29:05-52-00
- End time:   2026-05-29:05-54-25

## Purpose
Test whether a tighter SPSA gain schedule can refine the 140 Hz quiet spot more stably than the first SPSA pass.

## Hypothesis
If we start from the same calibration seed but use smaller SPSA steps and more rounds, then the candidate should settle closer to a repeatable quiet spot because the search will move more cautiously around the better region already found.

## Control
The previous calibration-seeded SPSA run with a coarser step schedule.

## Variable
Use smaller amplitude/phase perturbations and more refinement rounds around the same calibration seed.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control, especially the confirmation mean and final hold.

## Stop Condition
Stop if the tighter schedule still cannot improve the confirmation mean or final hold, or if it simply converges to a similar unstable point.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, smaller SPSA step sizes, same geometry
- Source settings: JBL Flip 5 source, source amplitude `0.16`
- Anti-noise settings: Mac output device `2`, anti-noise amplitude within the same search bounds
- Commit hash: current working tree before this run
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
  --spsa-rounds 6 \
  --spsa-amplitude-step 0.01 \
  --spsa-phase-step-deg 18 \
  --spsa-move-fraction 0.4 \
  --spsa-amplitude-decay 0.8 \
  --spsa-phase-decay 0.8 \
  --spsa-seed 1 \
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
The finer SPSA schedule still converges to a candidate that improves briefly but does not survive confirmation or the final hold.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-055247_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-055247_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-055247_phone_quiet_spot_search/report.json`

## Results
The tighter SPSA schedule improved the 140 Hz result enough to clear the short proof gate.

Key results:
- Calibration seed reused from `runs/20260528-200942/secondary_path_ir.npy`
- Best evaluated candidate: `140 Hz / 0.08 / 299.85°`
- Best evaluated reduction: `2.24 dB` versus local source-only control
- Confirmation mean reduction: `4.01 dB` over 2 repeats
- Final hold reduction: `4.09 dB` over 2 s
- Success gate: `3 dB for 2 s`
- Outcome: passed

Notable pattern:
- Smaller SPSA steps and more rounds produced a more stable candidate than the first SPSA pass.
- The best candidate remained in the same 140 Hz neighborhood, but the amplitude and phase settled differently.
- This is still not the full `6 dB for 10 s` proof, but it is a stronger and more repeatable short hold than the first SPSA attempt.

## Decision
- `promote`

## Conclusion
The calibration-seeded SPSA path is viable for short proofs in the current geometry. It can now clear the `3 dB for 2 s` gate, which means the remaining work is about extending the hold duration and depth rather than proving the controller can move the metric at all.

## Next Step
Use the tighter SPSA schedule as the new baseline, then work on extending the hold duration toward the full `6 dB for 10 s` goal.

## Notes
Keep the harness intact; we are only tuning the search schedule and reusing the same calibration seed.
