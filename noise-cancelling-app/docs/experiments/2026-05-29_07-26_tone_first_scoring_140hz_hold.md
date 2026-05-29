# Experiment: tone-first scoring 140 Hz hold

## Status
- `running`
- Start time: 2026-05-29:07-26-00
- End time:   2026-05-29:07-36-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Check whether making the quiet-spot search tone-first instead of RMS-first improves the actual `140 Hz` tone reduction at the phone.

## Hypothesis
If candidate selection and success gating prioritize `140 Hz` tone reduction first, then the final hold will improve, because the search will stop preferring broadband RMS changes that do not actually cancel the target tone.

## Control
The latest fast-relock run that still used RMS-first selection for candidate ranking and success gating.

## Variable
Make the search, confirmation, and success gate tone-first so the controller optimizes the `140 Hz` bin directly.

## Primary Metric
Phone-measured `140 Hz` tone reduction in dB versus local source-only control during the full `10 s` hold.

## Stop Condition
Stop if tone-first scoring still does not produce a durable improvement in the `140 Hz` tone reduction.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, LG_H870 Android phone as mic/feedback point
- Signal type: single `140 Hz` tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, stronger relock rounds, shorter relock score window, tone-first candidate ranking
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
The search may still find only short-lived tone improvements or may continue to collapse over the full 10 seconds.

## Artifacts
- `runs/phone_quiet_spot_search/20260529-072757_phone_quiet_spot_search/config.json`
- `runs/phone_quiet_spot_search/20260529-072757_phone_quiet_spot_search/phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/20260529-072757_phone_quiet_spot_search/report.json`

## Results
- Best short-lived candidate: `140 Hz / 0.086 / 260.25°`
- Best single evaluation: `2.03 dB` RMS reduction and `1.97 dB` tone reduction vs local source-only control
- Confirmed mean: `0.0 dB` across the strongest repeatable candidate
- Final 10-second hold: `-0.008 dB` tone reduction, `-0.017 dB` RMS reduction
- Success gate: `6 dB for 10 s`
- Outcome: failed

## Decision
- `repeat`

## Conclusion
Tone-first scoring did improve the short-lived search surface in the right direction, but it still did not produce a durable 10-second `140 Hz` quiet spot. The best short-lived candidate had positive tone reduction, yet the confirmation pass and final hold still collapsed back to control.

## Next Step
Keep the tone-first metric alignment, but look for a better hold/stabilization strategy or a geometry change rather than expecting more candidate-ranking changes to fix the full 10-second hold.

## Notes
This run is specifically to test whether the algorithm was optimizing the wrong metric before.
