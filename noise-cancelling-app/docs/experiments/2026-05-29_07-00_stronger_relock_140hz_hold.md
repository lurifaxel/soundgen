# Experiment: stronger relock 140 Hz hold

## Status
- `done`
- Start time: 2026-05-29:07-00-00
- End time:   2026-05-29:07-10-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Test whether a stronger multi-round SPSA relock between hold segments can rescue the 10-second `140 Hz` quiet spot when phase anchoring alone is not enough.

## Hypothesis
If each 1-second hold segment is re-anchored to the current source phase and then given a small multi-round SPSA relock step, then the phone-measured `140 Hz` reduction will hold better across the full 10-second window, because the controller can correct both phase drift and amplitude drift more aggressively.

## Control
The previous combined phase-tracking plus single-relock run that still failed the 10-second hold.

## Variable
Increase the number of relock rounds between hold segments and make the relock step smaller/more local.

## Primary Metric
Phone-measured 140 Hz reduction in dB versus local source-only control during the full 10-second hold.

## Stop Condition
Stop if stronger relock still does not produce a materially better 10-second hold.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, Android LG phone as mic/feedback point
- Signal type: single 140 Hz tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, multiple relock rounds between segments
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
Even a stronger local relock cannot beat the geometry drift, so the 10-second hold stays close to control or only slightly better.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.080496 / 279.1428°`
- Best single evaluation: `4.07 dB` tone reduction / `3.99 dB` RMS reduction on the best short-lived point
- Confirmed mean: `0.0 dB` across the strongest repeatable candidate
- Final 10-second hold: `-0.27 dB`
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
The stronger relock did improve the search surface and produced a better short-lived 140 Hz candidate, but it still did not hold through the full 10 seconds. In this geometry, more local relock is helping exploration more than stability.

## Next Step
Treat stronger relock as a search aid, not a stability fix. The next useful change should address how the hold is stabilized, not just how quickly the relock search moves.

## Notes
This run keeps the phase re-anchoring logic but increases the relock intensity between segments.
