# Experiment: live phase-tracking plus relock 140 Hz hold

## Status
- `running`
- Start time: 2026-05-29:06-53-00
- End time:   YYYY-MM-DD:HH-MM-SS

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Check whether combining per-segment phase re-anchoring with a tiny SPSA relock step keeps the 140 Hz quiet spot more stable than phase tracking alone.

## Hypothesis
If the hold phase re-anchors to the current source phase on every segment and also allows a small relock SPSA step between segments, then the phone-measured 140 Hz reduction will hold longer than either fixed-bias or phase-only hold logic, because the controller can correct both phase drift and amplitude drift during the 10-second window.

## Control
The previous live phase-tracking hold run that re-anchored phase every segment but still failed the 10-second hold.

## Variable
Allow a small SPSA relock step between hold segments even when phase re-anchoring is active.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if the combined relock still does not produce a materially better 10-second hold.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, small relock between hold segments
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
  --final-hold-relock-rounds 1 \
  --final-hold-lock-amplitude-step 0.006 \
  --final-hold-lock-phase-step-deg 6 \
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
The small relock step still cannot overcome the current geometry and phase drift, so the 10-second hold remains weak.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.0888928 / 306.05352°`
- Best single evaluation: `4.39 dB` reduction vs local source-only control
- Confirmed mean: `0.0 dB` across the strongest repeatable candidate
- Final 10-second hold: `-0.34 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
Adding a tiny SPSA relock between hold segments did not rescue the 10-second hold. The controller can still find short-lived positive candidates, but the long-hold behavior remains unstable enough that phase tracking plus relock is not yet sufficient.

## Next Step
Treat the relock path as useful for exploration, but not yet as a solution to long-hold stability in this geometry.

## Notes
This run keeps the phase re-anchoring change but enables the existing SPSA relock path between segments as well.
