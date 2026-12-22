# Experiment: local-ascent hold 140 Hz

## Status
- `failed`
- Start time: 2026-05-29:08-34-00
- End time:   2026-05-29:08-43-24

## Purpose
Test whether the final hold works better if it follows local relock ascent instead of snapping back to the historical best candidate after each segment.

## Hypothesis
If the hold path keeps the best candidate for the current local neighborhood and only switches when a relock step improves the current segment, then the final `10 s` tone reduction will improve, because the controller can follow a drifting quiet spot instead of repeatedly jumping back to an older global winner.

## Control
The recent phase-freeze hold run that preserved historical bests but still collapsed to `0 dB` over the full `10 s`.

## Variable
Keep calibration-seeded SPSA, tone-first scoring, and phase freeze, but make the hold path follow local ascent instead of reverting to the historical best candidate on every relock step.

## Primary Metric
Phone-measured `140 Hz` tone reduction in dB versus local source-only control during the full `10 s` hold.

## Stop Condition
Stop if local-ascent tracking still fails to produce a durable improvement in the final `10 s` reduction.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, LG_H870 Android phone as mic/feedback point
- Signal type: single `140 Hz` tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, tone-first scoring, phase freeze during hold, local-ascent hold tracking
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
The local-ascent tracker may still fail to keep the quiet spot alive for the full `10 s`.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- The hardware diagnostic passed only after the JBL Flip 5 was explicitly selected as the active Mac output; then the phone saw a real `140 Hz` source and anti-noise authority at the mic.
- The local-ascent hold path did surface strong local pockets during SPSA and relock, including a very strong short-lived `140 Hz` candidate in the search phase.
- The final combined `10 s` hold still failed the gate with `-0.888 dB` tone reduction and `-0.888 dB` RMS reduction.
- Final success gate: `6 dB for 10 s`, failed.

## Decision
- `repeat`

## Conclusion
Local-ascent tracking is a better shape of hold logic than snapping back to the historical best, but it still does not produce a durable quiet spot in this geometry. The final aggregate remained below control even though the search and relock phases found promising local pockets.

## Next Step
Try a different stabilization strategy or a geometry/placement change rather than more local-ascent tuning.

## Notes
This is a narrower hold strategy change, not a new search strategy.
