# Experiment: best-so-far hold guard 140 Hz final retry

## Status
- `failed`
- Start time: 2026-05-29:07-57-00
- End time:   2026-05-29:08-07-00

Approximate time spent on different stages in the experiment, e.g. diagnostics, waiting for phone GUI, etc. as seen in session transcripts.

- phase 1: pending

## Purpose
Retry the best-so-far hold guard after hardening the reducer, to see whether preserving the best `140 Hz` candidate seen so far improves the `10 s` hold.

## Hypothesis
If the hold stage keeps the best tone-reduction candidate seen so far and the reducer can now summarize the full hold reliably, then the final `10 s` tone reduction will improve compared with the tone-first run, because worse relock rounds can no longer overwrite a better hold candidate and the report will complete instead of crashing.

## Control
The previous tone-first hold run and the earlier best-so-far attempts that either drifted or crashed in the reducer.

## Variable
Keep the best-so-far hold candidate and use the fixed reducer to summarize the full hold reliably.

## Primary Metric
Phone-measured `140 Hz` tone reduction in dB versus local source-only control during the full `10 s` hold.

## Stop Condition
Stop if the best-so-far guard still fails to produce a meaningful gain in the final `10 s` reduction.

## Setup
- Device(s): MacBook Pro speakers for anti-noise, JBL Flip 5 as noise source, LG_H870 Android phone as mic/feedback point
- Signal type: single `140 Hz` tone
- Control path: Mac script talking to the phone server over HTTP, with `adb reverse` for the phone app/server path
- Important parameters: calibration-seeded SPSA, phase-aware hold lock, stronger relock rounds, shorter relock score window, tone-first candidate ranking, best-so-far hold guard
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
The hold may still track but not accumulate enough tone reduction over the full `10 s`.

## Artifacts
- `runs/phone_quiet_spot_search/.../config.json`
- `runs/phone_quiet_spot_search/.../phone_mic_samples.jsonl`
- `runs/phone_quiet_spot_search/.../report.json`

## Results
- The rerun made it through the search and hold logic but still did not produce the `6 dB for 10 s` proof.
- Several intermediate relock probes showed strong local tone reductions, including a `51 dB` short-lived candidate in the search phase and `4-8 dB`-class hold probes, but the final aggregate still did not reach the proof target.
- Final hold reduction: `0.0 dB` tone reduction, `0.0 dB` RMS reduction.

## Decision
- `repeat`

## Conclusion
The best-so-far hold guard improves the local hold search surface, but it still does not turn into a durable `10 s` quiet spot in the current geometry.

## Next Step
Use the guard as a search helper only. The next useful step is a different stabilization strategy or a geometry change, not more overwrite-prevention tuning.

## Notes
This is the same hold idea as before, but with the reducer bug fixed so the full hold can actually complete.
