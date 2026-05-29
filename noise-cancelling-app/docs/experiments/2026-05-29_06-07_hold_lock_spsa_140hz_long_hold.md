# Experiment: hold-lock SPSA 140 Hz long hold

## Status
- `done`
- Start time: 2026-05-29:06-07-00
- End time:   2026-05-29:06-12-00

## Purpose
Check whether a two-stage final hold with a mid-hold relock can keep the 140 Hz quiet spot alive longer than a static 10-second hold.

## Hypothesis
If we let the best candidate run for one hold window, then do one small SPSA relock and continue, the final 10-second result will improve because the controller can recover from drift instead of freezing the initial candidate.

## Control
The previous reduction-first SPSA long-hold run that still failed the 10-second gate.

## Variable
Use the new two-stage final hold with a mid-hold relock step.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if the relock step does not improve the long hold or if the result still collapses below the real gate.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: same calibration seed, same tighter SPSA schedule, two-stage final hold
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
  --target-reduction-db 6 \
  --required-success-sec 10 \
  --final-hold-sec 10 \
  --final-hold-lock-sec 5 \
  --final-hold-lock-amplitude-step 0.006 \
  --final-hold-lock-phase-step-deg 6 \
  --final-control-sec 10
```

## Procedure
1. Inspect the target UI/device state.
2. Create or update this note.
3. Verify the actual hardware in use, and do not assume a device chain from memory or prior runs.
4. Run the smallest meaningful test.
5. Repeat only if the result is surprising or borderline.

## Expected Failure Mode
The relock step still cannot keep the second half of the hold near the short-proof level.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
The two-stage hold-lock did not rescue the long hold.

Key results:
- Mid-hold relock candidate: `140 Hz / 0.094 / 303.45°` after the first 5-second segment
- Final hold candidate after relock: `140 Hz / 0.097 / 300.45°`
- Combined final 10-second hold reduction: `-3.99 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

Notable pattern:
- The relock step shifted the candidate, but the second half still degraded.
- Splitting the hold into two segments did not make the candidate more durable.
- This suggests the limiting factor is not just “freezing the candidate too early”; the current geometry still does not support a stable 10-second quiet spot.

## Decision
- `discard`

## Conclusion
The mid-hold relock did not improve the long-hold result. Hold-lock logic alone is not enough in the current geometry.

## Next Step
Stop spending time on hold-lock variants for this geometry unless the physical setup changes.

## Notes
This is still the same geometry and the same calibration seed; the only new behavior is the mid-hold relock.
